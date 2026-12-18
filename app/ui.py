"""Streamlit chat UI.   Run:  streamlit run app/ui.py"""
import sys
import time
import uuid
from pathlib import Path

import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent))  # so "app" imports work under streamlit
from app.agent import ask, build_agent  # noqa: E402
from app.config import CHAT_MODEL  # noqa: E402

st.set_page_config(page_title="CRM Copilot", page_icon=":material/support_agent:")

# Short pill label -> full question (English and Egyptian Arabic examples).
SUGGESTIONS = {
    ":material/event: Follow-ups today": "Which customers need a follow-up today?",
    ":material/translate: مين محتاج متابعة؟": "مين محتاج follow-up النهارده؟",
    ":material/business: Summarize a customer": "Summarize Nile Bites Foods",
    ":material/calculate: Discount check": "Nile Bites asked for 15% off a 120,000 EGP annual plan. Is that allowed, and what would the price be?",
    ":material/policy: Free trial policy": "How long is the free trial?",
}

TOOL_LABELS = {
    "list_followups": "Checked follow-ups",
    "get_customer": "Looked up the customer",
    "get_deals": "Fetched deals",
    "calculate_discount": "Calculated the discount",
    "search_sales_policy": "Searched the sales policy",
}


@st.cache_resource  # build the agent once, not on every rerun
def get_agent(model_name: str):
    return build_agent(model_name)


def new_chat() -> None:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []


def draw_tools(tools: list[str], seconds: float) -> None:
    """Collapsed 'Used N tools' toggle with one step per tool call."""
    label = f"Used {len(tools)} tool{'s' if len(tools) != 1 else ''} · {seconds:.0f}s"
    with st.status(label, type="compact", state="complete"):
        for name in tools:
            st.status(TOOL_LABELS.get(name, name), type="step", state="complete")


with st.sidebar:
    st.title("CRM Copilot", icon=":material/support_agent:")
    st.caption("Sales assistant for reps. Every fact comes from the CRM database or the sales policy, never from the model's memory.")
    st.button("New chat", icon=":material/edit_square:", width="stretch", on_click=new_chat)
    st.space("small")
    show_tools = st.toggle("Show tool calls", value=True)
    model = st.text_input("Model", CHAT_MODEL, help="Format: provider:model")
    st.caption("Practice version with fictional data.")

if "thread_id" not in st.session_state:
    new_chat()
history = st.session_state.messages

prompt = st.chat_input("Ask about customers, deals, follow-ups or the sales policy")

if not history:
    st.title("What can I help you with?")
    st.caption("Ask in English or Arabic. Pick an example or type your own question below.")
    slot = st.empty()
    picked = slot.pills("Try asking", list(SUGGESTIONS), label_visibility="collapsed", key="start_pills")
    if picked:
        prompt = SUGGESTIONS[picked]
    if prompt:
        slot.empty()  # hide the suggestions before the first reply renders
else:
    for m in history:
        with st.chat_message(m["role"]):
            if m.get("tools") and show_tools:
                draw_tools(m["tools"], m["seconds"])
            st.markdown(m["content"])

if prompt:
    history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.status(":shimmer[Thinking]", type="compact") as status:
            start = time.time()
            try:
                out = ask(get_agent(model), prompt, thread_id=st.session_state.thread_id)
            except Exception as error:  # show the problem instead of a stack trace
                out = None
                text = str(error)
                failure = ("The model provider's rate limit was reached. Wait a few minutes, or switch the model in the sidebar (for example groq:openai/gpt-oss-20b, which has a separate limit)."
                           if "429" in text or "rate limit" in text.lower() else text[:300])
            seconds = time.time() - start
        if out is None:
            status.update(label="Something went wrong", state="error")
            st.error(failure, title="The copilot could not answer", icon=":material/error:")
            history.pop()  # let the user retry the same question
        else:
            status.update(label="Done", state="complete")
            st.markdown(out["answer"])
            history.append({"role": "assistant", "content": out["answer"], "tools": out["tools_called"], "seconds": seconds})
    if out is not None:
        st.rerun()  # redraw from history so the tool toggle and suggestions state are consistent
