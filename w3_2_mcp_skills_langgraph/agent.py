import asyncio
import logging
import sys
from datetime import date
from pathlib import Path

import litellm
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_litellm import ChatLiteLLM
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command, interrupt
from mcp import Client, StdioServerParameters

# --- Settings ---
MODEL = "ollama_chat/qwen3:8b"   # match a name from "ollama list"
API_BASE = "http://localhost:11434"
SERVER_FILE = "mcp_server.py"
SKILL_FILE = "skills/work-travel/SKILL.md"
CITY = "Mumbai"
TRIP_DATE = "2026-12-15"
NEEDS_APPROVAL = {"book_flight"}

litellm.drop_params = True
HERE = Path(__file__).parent
SERVER = StdioServerParameters(command=sys.executable, args=[str(HERE / SERVER_FILE)])


log = logging.getLogger("agent")
log.setLevel(logging.DEBUG)
log.propagate = False
console = logging.StreamHandler()
console.setLevel(logging.INFO)  # change to DEBUG to see full tool results
logfile = logging.FileHandler(HERE / "agent.log", encoding="utf-8")  # everything
for handler in (console, logfile):
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-5s %(message)s", "%H:%M:%S"))
    log.addHandler(handler)


class State(MessagesState):
    decisions: dict  # tool call id -> what the human typed


class TravelAgent:
    """Connects the model, the MCP server, the skill and the approval step."""

    def __init__(self, model, client):
        self.model = model
        self.client = client
        self.tools = []
        self.booked = []  # flight ids booked successfully
        self.graph = self._build_graph()
        self.config = {"configurable": {"thread_id": "trip-1"},
                       "recursion_limit": 25}  # stops endless loops

    # --- Setup ---
    async def load_tools(self):
        listed = await self.client.list_tools()
        self.tools = [{"type": "function", "function": {
            "name": t.name, "description": t.description, "parameters": t.input_schema}}
            for t in listed.tools]
        log.info("SETUP  tools: %s", [t.name for t in listed.tools])

    async def first_messages(self):
        skill = (HERE / SKILL_FILE).read_text(encoding="utf-8")
        profile = (await self.client.read_resource("travel://profile")).contents[0].text
        prompt = await self.client.get_prompt("plan_trip", {"city": CITY, "day": TRIP_DATE})
        system = f"Today is {date.today()}.\n\n{skill}\n\nProfile:\n{profile}"
        return {"messages": [SystemMessage(system),
                             HumanMessage(prompt.messages[0].content.text)]}

    # --- Graph nodes ---
    async def call_model(self, state: State):
        log.info("MODEL  thinking (%d messages so far)", len(state["messages"]))
        # After both legs are booked, offer no tools, so the model has to wrap up
        model = self.model if len(self.booked) >= 2 else self.model.bind_tools(self.tools)
        reply = await model.ainvoke(state["messages"])
        if reply.tool_calls:
            log.info("MODEL  wants: %s", [c["name"] for c in reply.tool_calls])
        else:
            log.info("MODEL  gave a final answer")
        return {"messages": [reply]}

    def review(self, state: State):
        # Nothing with side effects here: this node re-runs after each resume
        decisions = {}
        for call in state["messages"][-1].tool_calls:
            if call["name"] not in NEEDS_APPROVAL:
                continue
            if call["args"].get("flight_id") in self.booked:
                decisions[call["id"]] = "it is already booked"  # don't ask you again
            else:
                decisions[call["id"]] = interrupt({"tool": call["name"], "args": call["args"]})
        return {"decisions": decisions}

    async def run_tools(self, state: State):
        results = []
        for call in state["messages"][-1].tool_calls:
            answer = state["decisions"].get(call["id"], "y")
            if answer.strip().lower() == "y":
                log.info("TOOL   %s %s", call["name"], call["args"])
                result = await self.client.call_tool(call["name"], call["args"])
                text = "\n".join(block.text for block in result.content)
                log.log(logging.WARNING if result.is_error else logging.DEBUG,
                        "RESULT %s", text)
                if call["name"] == "book_flight" and not result.is_error:
                    self.booked.append(call["args"]["flight_id"])
            else:
                text = f"Not done. The user rejected this and said: {answer}"
                log.info("REJECT %s: %s", call["name"], answer)
            results.append(ToolMessage(text, tool_call_id=call["id"]))
        return {"messages": results}

    def next_step(self, state: State):
        return "review" if state["messages"][-1].tool_calls else END

    def _build_graph(self):
        graph = StateGraph(State)
        graph.add_node("model", self.call_model)
        graph.add_node("review", self.review)
        graph.add_node("tools", self.run_tools)
        graph.add_edge(START, "model")
        graph.add_conditional_edges("model", self.next_step, ["review", END])
        graph.add_edge("review", "tools")
        graph.add_edge("tools", "model")
        return graph.compile(checkpointer=InMemorySaver())  # needed for interrupts

    # --- Conversation ---
    def ask_approval(self, request):
        log.info("REVIEW waiting for approval of %s", request['tool'])
        print(f"\nAPPROVE? {request['tool']} {request['args']}")
        return input("y to approve, 'stop' to end, or type why not: ")

    async def run(self):
        await self.load_tools()
        step = await self.first_messages()
        while True:
            state = await self.graph.ainvoke(step, self.config)
            if "__interrupt__" in state:
                answer = self.ask_approval(state["__interrupt__"][0].value)
                if answer.strip().lower() == "stop":
                    print("Stopped. Booked so far:", self.booked or "nothing")
                    break
                step = Command(resume=answer)
                continue
            print("\nAgent:", state["messages"][-1].text)
            reply = input("\nYou (or 'quit'): ")
            if reply.strip().lower() == "quit":
                break
            step = {"messages": [HumanMessage(reply)]}


async def main(model=None):
    model = model or ChatLiteLLM(
        model=MODEL, api_base=API_BASE, temperature=0, model_kwargs={"num_ctx": 8192})
    async with Client(SERVER) as client:
        await TravelAgent(model, client).run()


if __name__ == "__main__":
    asyncio.run(main())