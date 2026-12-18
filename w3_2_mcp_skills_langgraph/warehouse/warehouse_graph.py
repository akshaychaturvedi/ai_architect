import asyncio
import json
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from logger import logger
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# =============================================================================
# 1. Graph State Contract
# =============================================================================
# Shared across all nodes and checkpointed between turns (especially across
# Human-in-the-Loop interrupts).
class GraphState(TypedDict):
    item_id: str
    stock: dict | None
    vendors: list[dict]
    proposal: dict | None
    approved: bool | None
    po_result: dict | None
    summary: str


# =============================================================================
# 2. MCP Client Helpers
# =============================================================================
# Each helper opens a short-lived stdio session to warehouse_mcp.py, which in turn
# calls the FastAPI service backed by the Peewee SQLite database.
def _parse_text_json(res) -> dict | list | str:
    if getattr(res, "isError", False):
        logger.error("MCP tool returned isError=True: %s", res.content)
        return {}

    structured = getattr(res, "structuredContent", None)
    if isinstance(structured, dict):
        logger.debug("MCP structuredContent keys=%s", list(structured.keys()))
        for key in ("result", "vendors", "items", "data"):
            if isinstance(structured.get(key), list):
                return structured[key]

    for part in res.content:
        text = getattr(part, "text", None)
        if not text:
            continue
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            logger.warning("MCP text was not valid JSON: %r", text[:200])
            return text

        if isinstance(parsed, str):
            try:
                parsed = json.loads(parsed)
            except json.JSONDecodeError:
                return parsed

        if isinstance(parsed, dict):
            logger.debug(
                "MCP parsed dict keys=%s payload=%r", list(parsed.keys()), parsed
            )
            for key in ("result", "vendors", "items", "data"):
                if isinstance(parsed.get(key), list):
                    return parsed[key]

        return parsed

    logger.warning("MCP response contained no text JSON block")
    return {}


async def _load_context(item_id: str) -> tuple[dict, list[dict]]:
    """Fetch current stock telemetry and vendor quotes for a single item."""
    params = StdioServerParameters(command="python", args=["warehouse_mcp.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            stock = _parse_text_json(
                await session.call_tool("get_item_stock", {"item_id": item_id})
            )
            vendors = _parse_text_json(
                await session.call_tool("get_vendors_for_item", {"item_id": item_id})
            )
            return stock, vendors


async def _submit_po(proposal: dict) -> dict:
    """Commit an approved purchase order through the MCP write tool."""
    params = StdioServerParameters(command="python", args=["warehouse_mcp.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool(
                "create_purchase_order",
                {
                    "item_id": proposal["item_id"],
                    "vendor_id": proposal["vendor_id"],
                    "order_qty": proposal["order_qty"],
                    "reason": proposal["reason"],
                },
            )
            return _parse_text_json(res)


# =============================================================================
# 3. Workflow Nodes (Activities)
# =============================================================================
def inspect_node(state: GraphState) -> dict:
    item_id = state["item_id"]
    logger.info("[inspect] Fetching stock & vendors for item_id=%s", item_id)
    stock, vendors = asyncio.run(_load_context(item_id))
    logger.info(
        "[inspect] qty=%s reorder_point=%s needs_reorder=%s",
        stock.get("on_hand_quantity"),
        stock.get("reorder_point"),
        stock.get("needs_reorder"),
    )
    return {"stock": stock, "vendors": vendors}


def evaluate_node(state: GraphState) -> dict:
    stock = state.get("stock") or {}
    vendors = state.get("vendors")

    if isinstance(vendors, str):
        logger.warning(
            "[evaluate] vendors was a str (%r); attempting json.loads", vendors[:200]
        )
        try:
            vendors = json.loads(vendors)
        except json.JSONDecodeError:
            vendors = []

    # Normalize a single vendor dict into a list; reject error/empty payloads.
    if isinstance(vendors, dict):
        if "vendor_id" in vendors:
            logger.debug("[evaluate] Normalizing single vendor dict into list")
            vendors = [vendors]
        else:
            logger.error("[evaluate] Unexpected vendor dict payload: %r", vendors)
            return {"proposal": None}

    if not isinstance(vendors, list):
        logger.error(
            "[evaluate] Expected list or vendor dict, got %s: %r",
            type(vendors).__name__,
            vendors,
        )
        return {"proposal": None}

    vendor_dicts = [v for v in vendors if isinstance(v, dict) and "vendor_id" in v]
    if not stock.get("needs_reorder"):
        logger.info("[evaluate] No reorder needed for item_id=%s", state["item_id"])
        return {"proposal": None}

    eligible = [
        v
        for v in vendor_dicts
        if float(v["reliability_score"]) >= 0.85 and int(v["lead_time_days"]) <= 7
    ]
    if not eligible:
        logger.warning(
            "[evaluate] %s vendors checked, 0 eligible for item_id=%s",
            len(vendor_dicts),
            state["item_id"],
        )
        return {"proposal": None}

    vendor = sorted(
        eligible,
        key=lambda v: (-float(v["reliability_score"]), float(v["unit_price"])),
    )[0]
    order_qty = max(
        int(stock["daily_demand"]) * 14 - int(stock["on_hand_quantity"]),
        int(stock["safety_stock"]),
    )
    total_amount = round(order_qty * float(vendor["unit_price"]), 2)

    proposal = {
        "item_id": state["item_id"],
        "vendor_id": vendor["vendor_id"],
        "vendor_name": vendor["vendor_name"],
        "order_qty": order_qty,
        "total_amount": total_amount,
        "reason": f"Reorder {stock['item_name']} via {vendor['vendor_name']}",
    }
    logger.info(
        "[evaluate] Proposal ready: vendor=%s qty=%s total=%s",
        vendor["vendor_name"],
        order_qty,
        total_amount,
    )
    return {"proposal": proposal}


def route_after_eval(state: GraphState) -> Literal["hitl", "summarize"]:
    dest = "hitl" if state.get("proposal") else "summarize"
    logger.info("[route_after_eval] -> %s", dest)
    return dest


def hitl_node(state: GraphState) -> dict:
    logger.info("[hitl] Interrupting for approval: %s", state.get("proposal"))
    decision = interrupt(
        {"checkpoint": "APPROVE_PO", "proposal": state.get("proposal")}
    )
    approved = (
        bool(decision.get("approved")) if isinstance(decision, dict) else bool(decision)
    )
    logger.info("[hitl] Resumed with approved=%s", approved)
    return {"approved": approved}


def route_after_hitl(state: GraphState) -> Literal["execute_po", "summarize"]:
    dest = "execute_po" if state.get("approved") else "summarize"
    logger.info("[route_after_hitl] -> %s", dest)
    return dest


def execute_po_node(state: GraphState) -> dict:
    logger.info("[execute_po] Submitting approved PO via MCP")
    po = asyncio.run(_submit_po(state["proposal"]))
    return {"po_result": po}


def summarize_node(state: GraphState) -> dict:
    """Activity 5: Produce the final human-readable outcome."""
    if state.get("po_result"):
        po = state["po_result"]
        msg = (
            f"Created PO {po['po_id']} for {po['order_qty']} units "
            f"({po['vendor_name']}); stock={po['updated_on_hand_quantity']}"
        )
    elif state.get("proposal") and not state.get("approved"):
        msg = f"PO rejected at HITL gate for item {state['item_id']}"
    else:
        msg = f"No PO needed/eligible for item {state['item_id']}"
    logger.info("[summarize] %s", msg)
    return {"summary": msg}


builder = StateGraph(GraphState)
builder.add_node("inspect", inspect_node)
builder.add_node("evaluate", evaluate_node)
builder.add_node("hitl", hitl_node)
builder.add_node("execute_po", execute_po_node)
builder.add_node("summarize", summarize_node)

builder.add_edge(START, "inspect")
builder.add_edge("inspect", "evaluate")
builder.add_conditional_edges("evaluate", route_after_eval)
builder.add_conditional_edges("hitl", route_after_hitl)
builder.add_edge("execute_po", "summarize")
builder.add_edge("summarize", END)

graph = builder.compile(checkpointer=MemorySaver())


# =============================================================================
# 4. Conditional Routing Functions
# =============================================================================
def route_after_eval(state: GraphState) -> Literal["hitl", "summarize"]:
    """Route to HITL approval only when a valid reorder proposal exists."""
    return "hitl" if state.get("proposal") else "summarize"


def route_after_hitl(state: GraphState) -> Literal["execute_po", "summarize"]:
    """Execute the write tool only on explicit approval; otherwise summarize."""
    return "execute_po" if state.get("approved") else "summarize"


# =============================================================================
# 5. Graph Assembly & Compilation
# =============================================================================
builder = StateGraph(GraphState)

# Register nodes
builder.add_node("inspect", inspect_node)
builder.add_node("evaluate", evaluate_node)
builder.add_node("hitl", hitl_node)
builder.add_node("execute_po", execute_po_node)
builder.add_node("summarize", summarize_node)

# Wire linear and conditional transitions
builder.add_edge(START, "inspect")
builder.add_edge("inspect", "evaluate")
builder.add_conditional_edges("evaluate", route_after_eval)
builder.add_conditional_edges("hitl", route_after_hitl)
builder.add_edge("execute_po", "summarize")
builder.add_edge("summarize", END)

# MemorySaver keeps paused thread state in RAM for the lifetime of this process.
graph = builder.compile(checkpointer=MemorySaver())


# =============================================================================
# 6. Local Execution Entrypoint (Pause + Optional Resume)
# =============================================================================
if __name__ == "__main__":
    cfg = {"configurable": {"thread_id": "po-check-1"}}
    state_in: GraphState = {
        "item_id": "11111111-1111-4111-8111-111111111101",
        "stock": None,
        "vendors": [],
        "proposal": None,
        "approved": None,
        "po_result": None,
        "summary": "",
    }

    paused = graph.invoke(state_in, config=cfg)
    interrupts = paused.get("__interrupt__")

    if interrupts:
        payload = interrupts[0].value
        print("\n--- HITL APPROVAL REQUIRED ---")
        print(json.dumps(payload, indent=2))

        answer = input("Approve this PO? [y/N]: ").strip().lower()
        approved = answer in {"y", "yes"}

        done = graph.invoke(Command(resume={"approved": approved}), config=cfg)
        print("\nResult:", done["summary"])
    else:
        print("\nCompleted without interrupt:", paused.get("summary"))
