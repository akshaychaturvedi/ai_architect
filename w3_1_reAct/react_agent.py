import json
import logging

import httpx
import litellm
from litellm import completion
from pydantic import BaseModel, Field

litellm.drop_params = True

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(filename)s | %(message)s",
)

logger = logging.getLogger("ReActAgent")
logging.getLogger("LiteLLM").setLevel(logging.WARNING)

BASE_URL = "http://127.0.0.1:8000"
MODEL = "ollama/llama3:latest"
API_BASE = "http://localhost:11434"
MAX_DUPLICATE_ERRORS = 2

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_blocked_orders",
            "description": "List all currently blocked sales orders in mock S/4HANA.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_credit",
            "description": "Check credit limit and available credit for a customer linked to an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Sales order ID (UUID)",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "release_block",
            "description": "Release the block on a sales order only when available_credit >= order_total.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Sales order ID (UUID)",
                    },
                    "reason": {
                        "type": "string",
                        "description": "Justification for releasing the block",
                    },
                },
                "required": ["order_id", "reason"],
            },
        },
    },
]


class ToolCallRecord(BaseModel):
    step: int
    tool_name: str
    arguments: dict
    http_status: int | None = None
    succeeded: bool
    observation: dict | list | str


class OrderCreditAssessment(BaseModel):
    order_id: str
    customer_id: str
    order_total: float
    total_credit_limit: float
    available_credit: float
    credit_sufficient: bool
    released: bool = False


class AgentRunReport(BaseModel):
    user_prompt: str
    completed_normally: bool
    steps_taken: int
    duplicate_errors: int = 0
    assessments: list[OrderCreditAssessment] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    final_answer: str


def _canonical_key(name: str, args: dict) -> str:
    return f"{name}:{json.dumps(args, sort_keys=True)}"


def _compute_order_total(order_payload: dict) -> float:
    items = order_payload.get("items") or []
    return sum(
        float(item.get("quantity", 0)) * float(item.get("unit_price", 0))
        for item in items
    )


def execute_tool(
    name: str,
    args: dict,
    seen_calls: set[str],
    released_orders: set[str],
    orders_by_id: dict[str, dict],
    credit_by_order: dict[str, dict],
) -> tuple[str, int | None, bool, dict | list | str, bool]:
    """Execute a tool against the mock backend with duplicate and credit guardrails."""
    key = _canonical_key(name, args)
    if key in seen_calls:
        msg = {
            "error": "DUPLICATE_TOOL_CALL",
            "detail": f"{name} with {args} was already executed. Do not call it again; use prior results.",
        }
        return json.dumps(msg), None, False, msg, True

    order_id = args.get("order_id")

    if name == "release_block":
        if not order_id:
            msg = {
                "error": "MISSING_ORDER_ID",
                "detail": "order_id is required to release a block.",
            }
            return json.dumps(msg), None, False, msg, False
        if order_id in released_orders:
            msg = {
                "error": "ALREADY_RELEASED",
                "detail": f"Order {order_id} was already released.",
            }
            return json.dumps(msg), 409, False, msg, False

        order = orders_by_id.get(order_id)
        credit = credit_by_order.get(order_id)
        if order and credit:
            order_total = _compute_order_total(order)
            avail_credit = float(credit.get("available_credit", 0.0))
            if avail_credit < order_total:
                msg = {
                    "error": "INSUFFICIENT_CREDIT",
                    "detail": (
                        f"Blocked release for {order_id}: available_credit ({avail_credit}) "
                        f"< order_total ({order_total})."
                    ),
                }
                return json.dumps(msg), 422, False, msg, False

    logger.info("Executing tool: %s with args: %s", name, args)
    try:
        with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
            if name == "get_blocked_orders":
                resp = client.get("/sap/orders/blocked")
            elif name == "check_credit":
                cust_resp = client.get(f"/sap/customer_by_order/{order_id}")
                if cust_resp.status_code >= 400:
                    payload = {
                        "error": f"HTTP {cust_resp.status_code}",
                        "detail": cust_resp.text,
                    }
                    return json.dumps(payload), cust_resp.status_code, False, payload, False
                customer_id = cust_resp.json()
                resp = client.get(f"/sap/customers/{customer_id}/credit")
            elif name == "release_block":
                resp = client.post(
                    f"/sap/orders/release-order/{order_id}",
                    json={"reason": args.get("reason", "Approved credit check")},
                )
            else:
                payload = {"error": f"Unknown tool: {name}"}
                return json.dumps(payload), None, False, payload, False

        seen_calls.add(key)
        parsed: dict | list | str
        try:
            parsed = resp.json()
        except Exception:
            parsed = resp.text

        if resp.status_code >= 400:
            err_payload = {"error": f"HTTP {resp.status_code}", "detail": parsed}
            return json.dumps(err_payload), resp.status_code, False, err_payload, False

        if name == "release_block" and order_id:
            released_orders.add(order_id)

        return json.dumps(parsed), resp.status_code, True, parsed, False
    except Exception as exc:
        err_payload = {"error": f"Tool execution failed: {exc}"}
        return json.dumps(err_payload), None, False, err_payload, False


def run_react_loop(user_prompt: str, max_steps: int = 12) -> AgentRunReport:
    messages: list[dict] = [
        {
            "role": "system",
            "content": (
                "You are an SAP Order-to-Cash exception assistant. "
                "Follow these rules strictly:\n"
                "1. Call get_blocked_orders once.\n"
                "2. Call check_credit once for each blocked order_id.\n"
                "3. Compare available_credit against order total (quantity * unit_price). "
                "Only call release_block if available_credit >= order_total.\n"
                "4. Never repeat a tool call that already returned a result or error.\n"
                "5. Once all blocked orders and credit checks are inspected, stop calling tools and write your final answer."
            ),
        },
        {"role": "user", "content": user_prompt},
    ]

    seen_calls: set[str] = set()
    released_orders: set[str] = set()
    orders_by_id: dict[str, dict] = {}
    credit_by_order: dict[str, dict] = {}
    records: list[ToolCallRecord] = []

    duplicate_errors = 0
    steps_taken = 0
    completed_normally = False
    final_answer = ""

    for step in range(1, max_steps + 1):
        steps_taken = step
        force_no_tools = duplicate_errors >= MAX_DUPLICATE_ERRORS

        request_kwargs: dict = {
            "model": MODEL,
            "messages": messages,
            "api_base": API_BASE,
            "temperature": 0.1,
        }
        if not force_no_tools:
            request_kwargs["tools"] = TOOLS

        response = completion(**request_kwargs)

        msg = response.choices[0].message
        tool_calls = [] if force_no_tools else (getattr(msg, "tool_calls", None) or [])
        messages.append(msg.model_dump() if hasattr(msg, "model_dump") else dict(msg))

        if not tool_calls:
            final_answer = msg.content or ""
            completed_normally = True
            break

        for tc in tool_calls:
            fn_name = tc.function.name
            raw_args = tc.function.arguments or "{}"
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args

            print(f"[Step {step}] Calling {fn_name}({args})")
            obs_str, status_code, ok, parsed_obs, is_dup = execute_tool(
                fn_name,
                args,
                seen_calls,
                released_orders,
                orders_by_id,
                credit_by_order,
            )
            if is_dup:
                duplicate_errors += 1

            logger.info("Tool execution output: %s", obs_str)

            if fn_name == "get_blocked_orders" and ok and isinstance(parsed_obs, list):
                for order in parsed_obs:
                    if isinstance(order, dict) and "order_id" in order:
                        orders_by_id[order["order_id"]] = order

            elif fn_name == "check_credit" and ok and isinstance(parsed_obs, dict):
                oid = args.get("order_id")
                if oid:
                    credit_by_order[oid] = parsed_obs

            records.append(
                ToolCallRecord(
                    step=step,
                    tool_name=fn_name,
                    arguments=args,
                    http_status=status_code,
                    succeeded=ok,
                    observation=parsed_obs,
                )
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": obs_str,
                }
            )
    else:
        final_answer = "Stopped: reached maximum reasoning steps without a final answer."

    assessments: list[OrderCreditAssessment] = []
    for oid, order in orders_by_id.items():
        credit = credit_by_order.get(oid)
        if credit:
            order_total = _compute_order_total(order)
            limit_val = float(credit.get("total_credit_limit", 0.0))
            avail_val = float(credit.get("available_credit", 0.0))
            assessments.append(
                OrderCreditAssessment(
                    order_id=oid,
                    customer_id=str(credit.get("customer_id", "")),
                    order_total=order_total,
                    total_credit_limit=limit_val,
                    available_credit=avail_val,
                    credit_sufficient=(avail_val >= order_total),
                    released=(oid in released_orders),
                )
            )

    return AgentRunReport(
        user_prompt=user_prompt,
        completed_normally=completed_normally,
        steps_taken=steps_taken,
        duplicate_errors=duplicate_errors,
        assessments=assessments,
        tool_calls=records,
        final_answer=final_answer,
    )


if __name__ == "__main__":
    prompt = "Check blocked orders and credit status, and tell me which order can be safely released."
    logger.info("User prompt: %s", prompt)
    report = run_react_loop(user_prompt=prompt)
    print("\n--- FINAL ANSWER ---")
    print(report.final_answer)
    print("\n--- STRUCTURED REPORT ---")
    print(report.model_dump_json(indent=2))
