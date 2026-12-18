"""Streamlit chat UI.   Run:  streamlit run app/ui.py"""
import sys
import uuid
from pathlib import Path

import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent))  # so "app" imports work under streamlit
from app.agent import ask, build_agent  # noqa: E402
from app.config import CHAT_MODEL  # noqa: E402

st.set_page_config(page_title="CRM Copilot", page_icon="💼")
st.title("CRM Copilot")


@st.cache_resource  # build the agent once, not on every rerun
def get_agent(model_name: str):
    return build_agent(model_name)


with st.sidebar:
    model = st.text_input("Model (provider:model)", CHAT_MODEL)
    show_tools = st.toggle("Show tool calls", value=True)
    if st.button("New conversation"):
        st.session_state.clear()
        st.rerun()
    st.caption("Try: مين محتاج follow-up النهارده؟ · Summarize Nile Bites · "
               "سعر ١٢٠ ألف بخصم ١٥٪ كام؟ · How long is the free trial?")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("tools") and show_tools:
            st.caption("🔧 " + ", ".join(m["tools"]))

if question := st.chat_input("Ask about customers, deals, follow-ups or policy..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            out = ask(get_agent(model), question, thread_id=st.session_state.thread_id)
        st.markdown(out["answer"])
        if out["tools_called"] and show_tools:
            st.caption("🔧 " + ", ".join(out["tools_called"]))
    st.session_state.messages.append({"role": "assistant", "content": out["answer"], "tools": out["tools_called"]})
