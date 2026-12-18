"""Run the eval set and score the agent.

Two checks per question:
  1. tools  - did the agent call every expected tool? (and none when none are expected)
  2. answer - does the answer contain the key facts? (simple substring check)

Run:  python -m evals.run_evals            (from the project root)
Save results to compare runs after every change (prompt, model, tools).
"""
import json
import re
import time
from datetime import datetime
from pathlib import Path

from app.agent import ask, build_agent

HERE = Path(__file__).parent


def normalize(text: str) -> str:
    """Lowercase and unify formatting so '15 %', '15%' and '15\u00a0%' compare equal."""
    text = text.lower().replace("\u066c", ",").replace("\u00a0", " ").replace("\u202f", " ")
    return re.sub(r"\s+%", "%", text)


def main() -> None:
    agent = build_agent(with_memory=False)
    cases = [json.loads(line) for line in (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    results, tool_ok, answer_ok = [], 0, 0

    for c in cases:
        start = time.time()
        try:
            out = ask(agent, c["question"], thread_id=f"eval-{c['id']}")
        except Exception as e:  # noqa: BLE001
            out = {"answer": f"CRASH: {e}", "tools_called": []}
        called = set(out["tools_called"])
        expected = set(c["expected_tools"])
        t_pass = expected <= called if expected else not called
        a_pass = all(normalize(s) in normalize(out["answer"]) for s in c["must_contain"])
        tool_ok += t_pass
        answer_ok += a_pass
        results.append({**c, "tools_called": sorted(called), "answer": out["answer"],
                         "tools_pass": t_pass, "answer_pass": a_pass, "seconds": round(time.time() - start, 1)})
        print(f"[{'OK ' if t_pass and a_pass else 'BAD'}] #{c['id']:>2} tools={sorted(called)} {c['question'][:60]}")

    n = len(cases)
    print(f"\nTool selection: {tool_ok}/{n} ({tool_ok / n:.0%})   Answer facts: {answer_ok}/{n} ({answer_ok / n:.0%})")
    out_file = HERE / f"results_{datetime.now():%Y%m%d_%H%M}.json"
    out_file.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {out_file}")


if __name__ == "__main__":
    main()
