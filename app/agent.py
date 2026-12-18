"""The LangGraph agent: START -> llm -> (tools -> llm)* -> END."""
from datetime import date

from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.config import CHAT_MODEL
from app.tools import TOOLS

SYSTEM_PROMPT = """You are a sales copilot inside the company CRM. You help sales reps.
Today is {today}.

Rules:
- Use the tools for every fact: customers, deals, follow-ups, prices and policy. Never invent data.
- When the question names a customer, call get_customer for that customer first, even if policy
  is also needed, so the answer reflects their real deal and history.
- Use calculate_discount for any price or discount math. Never calculate in your head.
- If a tool says several customers match, ask the user which one.
- When asked to write a message to a customer, write a short, polite draft in the customer's
  language and say it is a DRAFT. You cannot send messages.
- Reply in the same language the user writes in (Egyptian Arabic or English). Be brief."""


def build_agent(model_name: str = CHAT_MODEL, with_memory: bool = True):
    llm = init_chat_model(model_name, temperature=0).bind_tools(TOOLS)

    def llm_node(state: MessagesState):
        system = SystemMessage(content=SYSTEM_PROMPT.format(today=date.today().isoformat()))
        return {"messages": [llm.invoke([system] + state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("llm", llm_node)
    builder.add_node("tools", ToolNode(TOOLS))
    builder.add_edge(START, "llm")
    builder.add_conditional_edges("llm", tools_condition)  # -> "tools" or END
    builder.add_edge("tools", "llm")

    # InMemorySaver keeps each conversation (thread_id) so follow-up questions work.
    return builder.compile(checkpointer=InMemorySaver() if with_memory else None)


def _as_text(content) -> str:
    """Some providers (Gemini) return a list of content blocks instead of a string."""
    if isinstance(content, str):
        return content
    parts = [b if isinstance(b, str) else b.get("text", "") for b in content if isinstance(b, (str, dict))]
    return "".join(parts)


def ask(agent, question: str, thread_id: str = "cli") -> dict:
    """Run one turn. Returns the final answer and the names of tools that were called."""
    result = agent.invoke(
        {"messages": [("user", question)]},
        config={"configurable": {"thread_id": thread_id}, "recursion_limit": 12},
    )
    new_msgs = result["messages"]
    # Only look at messages produced in this turn (after the last user message).
    last_user = max(i for i, m in enumerate(new_msgs) if m.type == "human")
    tools_called = [tc["name"] for m in new_msgs[last_user:] if m.type == "ai" for tc in (m.tool_calls or [])]
    return {"answer": _as_text(new_msgs[-1].content), "tools_called": tools_called}


if __name__ == "__main__":
    agent = build_agent()
    print("CRM copilot (Ctrl+C to quit)")
    while True:
        q = input("\nYou: ")
        out = ask(agent, q)
        print(f"\n[tools: {', '.join(out['tools_called']) or 'none'}]\nCopilot: {out['answer']}")
