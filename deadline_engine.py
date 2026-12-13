"""Deterministic deadline and workflow alerts for an authorized task snapshot.

No writes, scheduling, notifications, model calls or inferred delivery estimates.
Dates are calendar deadlines. Optional artwork stages must be supplied from the
same authorized workspace's validated histories, never another account.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta

STATUSES = {"Pending", "Assigned", "In Progress", "Proof Sent", "Completed"}
PRIORITIES = {"Low", "Medium", "High"}
ARTWORK_STAGES = {"Not started", "Draft", "Under review", "Changes requested",
                  "Approved", "Delivered"}
SEVERITIES = ("Critical", "High", "Watch")
RANK = {level: i for i, level in enumerate(SEVERITIES)}


def _text(value):
    return str(value).strip() if value is not None else ""


def _deadline(value):
    if type(value) is date:
        return value
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if value == parsed.isoformat() else None


def _assignee(value):
    name = _text(value)
    return "" if not name or name.casefold() == "unassigned" else name


def build_alerts(records, *, today, lookahead=3, capacity_warning=3,
                 artwork_stages=None):
    """Return prioritized one-row-per-task alerts and owner workload warnings.

    A pressured assignee has >= capacity_warning known open tasks due or overdue
    by the inclusive horizon; this is a count signal, not hours or availability.
    Unknown statuses require data review and do not enter workload counts.
    Completed tasks are excluded; missing/invalid fields are not silently fixed.
    """
    if type(today) is not date:
        raise ValueError("Reference date must be a calendar date.")
    if type(lookahead) is not int or not 1 <= lookahead <= 30:
        raise ValueError("Lookahead must be 1–30 days.")
    if type(capacity_warning) is not int or not 1 <= capacity_warning <= 100:
        raise ValueError("Workload warning threshold must be 1–100 tasks.")
    try:
        end = today + timedelta(days=lookahead)
    except OverflowError:
        raise ValueError("Reference date is too close to calendar limit.") from None
    stages = dict(artwork_stages or {})
    seen = set()
    workload = defaultdict(list)
    alerts = []
    for task in records:
        tid = _text(task.get("ID"))
        if not tid or tid in seen:
            raise ValueError("Task IDs must be nonempty and unique.")
        seen.add(tid)
        status = _text(task.get("Status"))
        priority = _text(task.get("Priority"))
        if status == "Completed":
            continue
        owner = _assignee(task.get("Assigned To"))
        deadline = _deadline(task.get("Deadline"))
        days = (deadline - today).days if deadline else None
        stage = stages.get(tid)
        reasons, actions, severity = [], [], None

        def flag(level, reason, action):
            nonlocal severity
            if severity is None or RANK[level] < RANK[severity]:
                severity = level
            if reason not in reasons:
                reasons.append(reason)
            if action not in actions:
                actions.append(action)

        if status not in STATUSES:
            flag("High", "Unknown task status", "Verify the task status before planning.")
        if deadline is None:
            flag("High", "Missing or invalid deadline", "Confirm a valid deadline with the requester.")
        if priority not in PRIORITIES:
            flag("Watch", "Unknown priority", "Confirm the task priority.")
        if stage is not None and stage not in ARTWORK_STAGES:
            flag("Watch", "Unknown artwork stage", "Review the artwork history.")

        if status in STATUSES and deadline is not None and deadline <= end:
            if owner:
                workload[owner].append(tid)
            if days < 0:
                level = "Critical" if priority == "High" or not owner else "High"
                flag(level, f"Overdue by {-days} day(s)", "Review the blocker and agree a recovery plan.")
            elif days == 0:
                level = "Critical" if priority == "High" or not owner else "High"
                flag(level, "Due today", "Confirm today's delivery or escalate the risk.")
            else:
                flag("High" if priority == "High" or not owner else "Watch",
                     f"Due in {days} day(s)", "Confirm progress and delivery readiness.")
            if not owner:
                flag("High", "Unassigned near deadline", "Review assignment candidates and approve an owner.")
            if priority == "High":
                flag("High", "High-priority deadline", "Prioritize this in the human workload review.")
            if stage == "Changes requested":
                flag("High", "Artwork changes requested", "Review feedback and confirm revision turnaround.")
            elif stage == "Under review" or (stage in (None, "Not started") and status == "Proof Sent"):
                flag("High", "Proof awaiting review", "Follow up with the reviewer; approval remains manual.")

        if severity:
            alerts.append({"ID": tid, "Work": _text(task.get("Work")) or "Untitled work",
                           "Category": _text(task.get("Category")) or "Unspecified",
                           "Assigned To": owner or "Unassigned",
                           "Status": status or "Unknown", "Priority": priority or "Unknown",
                           "Deadline": deadline.isoformat() if deadline else "",
                           "Days to deadline": days, "Severity": severity,
                           "Reasons": tuple(reasons), "Suggested actions": tuple(actions)})
    pressure = [{"Assigned To": owner, "Due or overdue": len(ids), "Task IDs": tuple(sorted(ids)),
                 "Warning": f"Review workload: {len(ids)} tasks due or overdue by {end.isoformat()}."}
                for owner, ids in workload.items() if len(ids) >= capacity_warning]
    pressure.sort(key=lambda x: (-x["Due or overdue"], x["Assigned To"].casefold(), x["Assigned To"]))
    alerts.sort(key=lambda item: (RANK[item["Severity"]],
                                  item["Days to deadline"] is None,
                                  item["Days to deadline"] if item["Days to deadline"] is not None else 0,
                                  item["ID"]))
    counts = {level: sum(a["Severity"] == level for a in alerts) for level in SEVERITIES}
    return {"as_of": today.isoformat(), "horizon_end": end.isoformat(), "lookahead": lookahead,
            "capacity_warning": capacity_warning, "counts": counts, "alerts": alerts,
            "workload_warnings": pressure}
