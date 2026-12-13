"""Local, read-only workflow assistant prototype.

The host must supply the current authorized workspace and session-only profiles.
No authentication, external inference, database writes, messaging or scheduling
takes place here. Returned recommendations are drafts for human review.
"""
from datetime import date
from collections.abc import Mapping
from creative_classifier import suggest
from assignment_engine import recommend, CATEGORIES, PRIORITIES
from reporting_engine import build_report, executive_summary
from deadline_engine import build_alerts

QUESTIONS = {
    "summarize": "summary",
    "summarize my workflow": "summary",
    "workflow summary": "summary",
    "what needs attention": "attention",
    "show deadline alerts": "attention",
    "deadline alerts": "attention",
    "show workload warnings": "workload",
    "workload warnings": "workload",
    "who is overloaded": "workload",
}


def _snapshot(records):
    """Copy the input for pure calculations; require unique canonical task IDs."""
    rows = []
    ids = set()
    for record in records:
        if not isinstance(record, Mapping):
            raise ValueError("Each task must be a record.")
        tid = str(record.get("ID") or "").strip()
        if not tid or tid in ids:
            raise ValueError("Task IDs must be present and unique.")
        ids.add(tid)
        rows.append({**record, "ID": tid})
    return tuple(rows)


def _date(value):
    if type(value) is not date:
        raise ValueError("Select a valid calendar date.")
    return value


def answer(question, records, *, today, lookahead=3, capacity_warning=3,
           artwork_stages=None):
    """Answer supported questions by dispatching existing deterministic engines.

    Match explicit intent; do not guess when a question is unsupported. Scope
    artwork context to task IDs in the supplied authorized snapshot, and return
    only the data needed for the selected question.
    """
    if not isinstance(question, str) or len(question) > 200:
        raise ValueError("Enter a supported question of at most 200 characters.")
    normalized = " ".join(question.strip().rstrip("?!.").casefold().split())
    intent = QUESTIONS.get(normalized)
    if intent is None:
        return {"intent": "unsupported",
                "message": "Choose a supported workflow question or use the request planner.",
                "supported_questions": tuple(QUESTIONS)}
    today = _date(today)
    tasks = _snapshot(records)
    ids = {r["ID"] for r in tasks}
    stages = {str(k): v for k, v in (artwork_stages or {}).items()
              if str(k) in ids}
    if intent == "summary":
        report = build_report(tasks, today=today)
        return {"intent": intent, "as_of": today.isoformat(),
                "counts": report["counts"],
                "completion_rate": report["completion_rate"],
                "message": executive_summary(report)}
    alerts = build_alerts(tasks, today=today, lookahead=lookahead,
                          capacity_warning=capacity_warning, artwork_stages=stages)
    common = {"intent": intent, "as_of": alerts["as_of"],
              "horizon_end": alerts["horizon_end"],
              "message": "Review with a human; this analysis makes no task changes."}
    if intent == "attention":
        return {**common, "counts": alerts["counts"], "alerts": alerts["alerts"]}
    return {**common, "workload_warnings": alerts["workload_warnings"],
            "capacity_warning": alerts["capacity_warning"]}


def plan_request(description, *, deadline, priority, profiles, records,
                 today, reviewed_category=None):
    """Classify a proposed task and show eligible candidates, never select one.

    The user explicitly chooses deadline and priority. An optional reviewed
    category can override the local classifier before ranking. No task ID or
    assignee is generated; existing creation controls must handle approval.
    """
    today = _date(today)
    deadline = _date(deadline)
    classification = suggest(description)
    category = classification["category"] if reviewed_category is None else reviewed_category
    if category not in CATEGORIES or priority not in PRIORITIES:
        raise ValueError("Choose a supported category and priority.")
    tasks = _snapshot(records)
    ranking = recommend(category, deadline, priority, profiles, tasks, today=today)
    return {"intent": "request_plan", "classification": classification,
            "draft": {"Work": description.strip(), "Category": category,
                      "Deadline": deadline.isoformat(), "Priority": priority,
                      "Assigned To": "", "Status": "Pending"},
            "candidate_review": ranking, "requires_human_approval": True,
            "message": "Draft only. Review category, deadline, priority and candidates in the existing creation workflow."}


def review_assignment(task_id, *, records, profiles, today):
    """Review only a selected, pending, unassigned authorized task."""
    today = _date(today)
    tasks = _snapshot(records)
    task = next((r for r in tasks if r["ID"] == str(task_id)), None)
    if task is None:
        raise ValueError("Choose a work request from this workspace.")
    assigned = str(task.get("Assigned To") or "").strip().casefold()
    if task.get("Status") != "Pending" or assigned not in ("", "unassigned"):
        raise ValueError("Choose an unassigned Pending work request.")
    try:
        raw = task.get("Deadline")
        deadline = raw if type(raw) is date else date.fromisoformat(raw)
        if type(raw) is not date and raw != deadline.isoformat():
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Review the task deadline before requesting assignment.") from None
    ranking = recommend(task.get("Category"), deadline, task.get("Priority"),
                        profiles, tasks, today=today)
    return {"intent": "assignment_review", "task_id": task["ID"],
            "candidate_review": ranking, "requires_human_approval": True,
            "message": "Review a candidate in the existing assignment controls. Nothing was assigned."}
