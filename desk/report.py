"""The audit report: who was asked what, why, and what the person decided.

It is built from the desk's own records, as plain text in Markdown, so a
compliance officer can read it in any editor.
"""

from datetime import datetime


def indent(text):
    """Quote text a stranger or the model wrote as an indented block, so it can never act as formatting."""
    return "\n".join("    " + line for line in str(text).splitlines() or [""])


def describe(item):
    args = item["args"]
    if item["tool"] == "apply_discount":
        return f"Discount: {args.get('percent')}% off for {args.get('account')}"
    if item["tool"] == "send_email":
        return f"Email to {args.get('to')}, subject: {args.get('subject')}"
    return f"{item['tool']} {args}"


def build_report(state):
    approvals, jobs = state["approvals"], state["jobs"]

    def count(status):
        return sum(1 for item in approvals if item["status"] == status)

    lines = [
        "# Approval Desk audit report",
        "",
        f"Created: {datetime.now().isoformat(timespec='seconds')}",
        "",
        f"{len(approvals)} requests needed a person: {count('approved')} approved, "
        f"{count('denied')} denied, {count('expired')} unanswered (counted as no), {count('waiting')} still waiting.",
        "",
        "## Decisions",
        "",
    ]
    if not approvals:
        lines += ["Nobody was asked about anything.", ""]
    for item in approvals:
        lines += [
            f"### #{item['id']} {describe(item)}",
            "",
            f"- Why a person was asked: {item['reason']}",
            f"- Asked: {item['asked_at']}",
            f"- Outcome: {item['status']}" + (f" at {item['decided_at']}" if item["decided_at"] else ""),
        ]
        if item["tool"] == "send_email":
            lines += ["- Email text the person saw:", "", indent(item["args"].get("body", "")), ""]
        else:
            lines.append("")

    lines += ["## What the assistant did", ""]
    if not jobs:
        lines += ["No requests yet.", ""]
    for job in jobs:
        who = job["customer_id"] or "a visitor who had not proved who they are"
        lines += [f"### Job {job['id']} for {who}: {job['status']}", "", "Visitor wrote:", "", indent(job["message"]), ""]
        result = job.get("result")
        if result:
            lines += ["Actions, in order:", ""] + [f"- {entry}" for entry in result["log"]] + [""]
    return "\n".join(lines)
