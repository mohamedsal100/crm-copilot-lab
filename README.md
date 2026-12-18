# CRM Copilot Lab

A sales copilot agent for a CRM, built with **LangGraph**. Sales reps ask in Egyptian Arabic or English;
the agent answers from the CRM database and the sales policy, using tools for every fact and calculation.

> Practice version of a real CRM copilot: fake data, same architecture.

![CRM Copilot UI](docs/ui.png)

## What it can do

| Ask | Tool(s) used |
|---|---|
| "مين محتاج follow-up النهارده؟" | `list_followups` |
| "Summarize Nile Bites Foods" | `get_customer` |
| "Show deals in negotiation" | `get_deals` |
| "120,000 EGP with 15% off?" | `calculate_discount` |
| "How long is the free trial?" | `search_sales_policy` (RAG) |
| "Nile Bites asked for 15%. Allowed?" | `get_customer` + `search_sales_policy` |
| "Write a WhatsApp follow-up to Delta Pharma" | `get_customer`, then drafts (never sends) |

## Architecture

```mermaid
flowchart LR
    U[Sales rep] --> UI[Streamlit UI<br/>app/ui.py]
    UI --> G
    subgraph G[LangGraph agent - app/agent.py]
        S((START)) --> L[llm node]
        L -- tool calls --> T[tools node]
        T --> L
        L -- final answer --> E((END))
    end
    T --> DB[(SQLite CRM<br/>app/db.py)]
    T --> R[Policy RAG<br/>app/rag.py] --> C[(Chroma)]
    T --> M[calculate_discount<br/>pure Python]
    G -. traces .-> LS[LangSmith]
```

Design rules:
- **The LLM never touches the database directly.** It calls tools; tools call `app/db.py`, which holds all SQL (read-only).
- **Facts and math live in code**, not in the model (`calculate_discount`, approvals by policy).
- **Tools never crash the agent.** Errors come back as text so the model can recover.
- **Conversation memory** per `thread_id` (`InMemorySaver`), so follow-up questions work.
- **Swappable model:** `CHAT_MODEL=provider:model` in `.env` (Groq, OpenAI, Anthropic...).

## Project structure

```
crm-copilot-lab/
├── app/
│   ├── config.py     # settings from .env
│   ├── db.py         # all SQL, read-only
│   ├── rag.py        # sales policy RAG (Chroma, keyword fallback)
│   ├── tools.py      # the 5 tools the agent can call
│   ├── agent.py      # LangGraph graph + CLI
│   └── ui.py         # Streamlit chat
├── data/
│   ├── seed_db.py    # creates crm.db with fake data (dates relative to today)
│   └── sales_policy.md
├── evals/
│   ├── questions.jsonl  # 20 test questions with expected tools + facts
│   └── run_evals.py     # scores tool selection and answer facts
├── requirements.txt
└── .env.example
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # add GROQ_API_KEY (free at console.groq.com)
python data/seed_db.py        # create the fake CRM
python -m app.agent           # chat in the terminal
streamlit run app/ui.py       # or chat in the browser
python -m evals.run_evals     # score the agent
```

Without `OPENAI_API_KEY`, the policy search uses a free keyword fallback instead of embeddings.

## Evals

`run_evals.py` checks two things for each of the 20 questions:
1. **Tool selection:** did the agent call the expected tools (and none for small talk)?
2. **Answer facts:** does the answer contain the key facts (e.g. `102,000` for 15% off 120,000)?

Results are saved to `evals/results_*.json`. Run it after every change to the prompt, model or tools,
and record the scores here:

| Date | Model | Tool selection | Answer facts | Change |
|---|---|---|---|---|
| 2026-12-18 | groq:openai/gpt-oss-120b | 19/20 (95%) | 19/20 (95%) | baseline. Misses: #4 (answer correct, but "15 %" with a space fails the "15%" substring check), #17 (skipped `get_customer`) |
| 2026-12-18 | groq:openai/gpt-oss-120b | 20/20 (100%) | 20/20 (100%) | checker ignores spaces before `%`; prompt: call `get_customer` first whenever a customer is named |
| 2026-12-18 | groq:openai/gpt-oss-20b | 19/20 (95%) | 20/20 (100%) | smaller model, same prompt. Miss: #11 (answer correct, but it searched the policy instead of calling `calculate_discount`) |

## Roadmap

- [ ] Human-in-the-loop: approve a WhatsApp draft before "sending" (LangGraph `interrupt`)
- [ ] `create_followup(customer, date)` write tool, behind approval
- [ ] LLM-as-judge for answer quality, on top of the substring checks
- [ ] Persistent memory (SQLite checkpointer) instead of in-memory
- [ ] Wrap the agent in a FastAPI endpoint for the real CRM front-end
