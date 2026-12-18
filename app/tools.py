"""Tools the agent can call.

Rules:
- The docstring is what the model reads to decide when to call a tool. Keep it clear.
- Facts and math live here, never in the model's head.
- Tools return short, readable text (not huge JSON) and never raise: errors come back as text.
"""
import functools
from datetime import date

from langchain_core.tools import tool

from app import db
from app.rag import search_policy


def _safe(fn):
    """Turn exceptions into a message the model can read and react to."""
    @functools.wraps(fn)  # keeps name, docstring and signature for the model
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001
            return f"ERROR: {e}"
    return wrapper


@tool
@_safe
def get_customer(name: str) -> str:
    """Look up a customer by company name or contact person (partial names work).
    Returns stage, owner, last contact, next follow-up, notes, deals and the latest interactions."""
    matches = db.find_customers(name)
    if not matches:
        return f"No customer matches '{name}'."
    if len(matches) > 1:
        names = ", ".join(m["company"] for m in matches)
        return f"Several customers match '{name}': {names}. Ask the user which one."
    c = matches[0]
    deals = db.deals_for_customer(c["id"])
    history = db.interactions_for_customer(c["id"])
    lines = [
        f"Company: {c['company']} | Contact: {c['contact_name']} ({c['phone']})",
        f"Industry: {c['industry']} | City: {c['city']} | Stage: {c['stage']} | Owner: {c['owner']}",
        f"Last contact: {c['last_contact']} | Next follow-up: {c['next_followup'] or 'none'}",
        f"Notes: {c['notes']}",
        "Deals: " + ("; ".join(f"{d['title']} ({d['value_egp']:,.0f} EGP, {d['stage']})" for d in deals) or "none"),
        "Recent interactions:",
        *[f"- {h['date']} [{h['channel']}] {h['summary']}" for h in history],
    ]
    return "\n".join(lines)


@tool
@_safe
def list_followups(owner: str = "") -> str:
    """List customers whose follow-up is due today or overdue.
    owner: optional sales rep name to filter by (e.g. 'Mohamed'). Leave empty for everyone."""
    today = date.today()
    rows = db.followups_due(today, owner or None)
    if not rows:
        return "No follow-ups due today."
    out = []
    for r in rows:
        status = "OVERDUE" if r["next_followup"] < today.isoformat() else "due today"
        out.append(f"- {r['company']} ({r['contact_name']}, {r['phone']}) | {r['stage']} | owner {r['owner']} | "
                   f"{status} ({r['next_followup']}) | {r['notes']}")
    return f"{len(rows)} follow-ups:\n" + "\n".join(out)


@tool
@_safe
def get_deals(stage: str = "") -> str:
    """List deals, optionally filtered by stage: lead, proposal, negotiation, won or lost.
    Includes each deal's value in EGP and the total pipeline value."""
    rows = db.deals_by_stage(stage or None)
    if not rows:
        return f"No deals found for stage '{stage}'."
    total = sum(r["value_egp"] for r in rows)
    lines = [f"- {r['company']}: {r['title']} | {r['value_egp']:,.0f} EGP | {r['stage']} | "
             f"close {r['expected_close']} | owner {r['owner']}" for r in rows]
    return f"{len(rows)} deals, total {total:,.0f} EGP:\n" + "\n".join(lines)


@tool
@_safe
def calculate_discount(price_egp: float, discount_percent: float) -> str:
    """Calculate the price after a discount and who must approve it under company policy.
    price_egp: original price in EGP. discount_percent: e.g. 15 for 15% (not 0.15)."""
    if not 0 <= discount_percent <= 100:
        return "ERROR: discount_percent must be between 0 and 100 (e.g. 15 for 15%)."
    final = price_egp * (1 - discount_percent / 100)
    if discount_percent <= 10:
        approval = "sales rep (no approval needed)"
    elif discount_percent <= 20:
        approval = "sales manager approval required"
    else:
        approval = "CEO approval required (only for deals above 500,000 EGP/year)"
    return (f"Original: {price_egp:,.2f} EGP | Discount: {discount_percent}% "
            f"(-{price_egp - final:,.2f} EGP) | Final: {final:,.2f} EGP | Approval: {approval}")


@tool
@_safe
def search_sales_policy(question: str) -> str:
    """Search the company sales policy: prices, discounts, approvals, free trials,
    payment terms, installments, deployment options, follow-up rules, commission, communication rules.
    question: write it in English, even if the user asked in Arabic (the policy is in English)."""
    return search_policy(question)


TOOLS = [get_customer, list_followups, get_deals, calculate_discount, search_sales_policy]
