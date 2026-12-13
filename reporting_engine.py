"""Read-only workflow snapshot reporting, using the existing task schema.

A date range selects *deadlines*, never creation or completion dates.
No database access, network calls, scheduled jobs, or write operations.
"""
from collections import Counter, defaultdict
from datetime import date, timedelta
import csv
import io

STATUSES = ("Pending", "Assigned", "In Progress", "Proof Sent", "Completed")
UNASSIGNED = "Unassigned"


def _text(value, fallback=""):
    return str(value).strip() if value is not None and str(value).strip() else fallback


def _date(value):
    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def _assignee(value):
    name = _text(value)
    return UNASSIGNED if not name or name.casefold() == "unassigned" else name


def build_report(records, *, today=None, start=None, end=None):
    """Return snapshot counts, grouped summaries, and one row per attention item.

    If a deadline range is requested, undated records are excluded from the
    range and counted separately as a data-quality warning. Completed tasks
    never count as overdue or due soon. Unknown statuses are not treated as
    completed. Records are read-only and no names are sent externally.
    """
    today = today or date.today()
    if not isinstance(today, date):
        raise ValueError("today must be a calendar date")
    if any(x is not None and not isinstance(x, date) for x in (start, end)):
        raise ValueError("Range endpoints must be calendar dates")
    if start is not None and end is not None and start > end:
        raise ValueError("Start date must not follow end date")

    counts = Counter(total=0, completed=0, open=0, overdue=0, due_today=0,
                     due_soon=0, unassigned=0, high_priority=0,
                     missing_deadline=0, unknown_status=0)
    status_counts = Counter()
    categories = Counter()
    team = defaultdict(lambda: Counter(total=0, completed=0, open=0, overdue=0))
    attention = []
    excluded_undated = 0
    soon = today + timedelta(days=3)
    for item in records:
        deadline = _date(item.get("Deadline"))
        if start is not None or end is not None:
            if deadline is None:
                excluded_undated += 1
                continue
            if (start is not None and deadline < start) or (end is not None and deadline > end):
                continue
        status = _text(item.get("Status"))
        category = _text(item.get("Category"), "Unspecified")
        assignee = _assignee(item.get("Assigned To"))
        priority = _text(item.get("Priority"), "Unspecified")
        complete = status == "Completed"
        known = status in STATUSES
        status_counts[status if known else "Unknown"] += 1
        categories[category] += 1
        counts["total"] += 1
        team[assignee]["total"] += 1
        if complete:
            counts["completed"] += 1
            team[assignee]["completed"] += 1
        else:
            counts["open"] += 1
            team[assignee]["open"] += 1

        reasons = []
        if not known:
            counts["unknown_status"] += 1
            reasons.append("Unknown status")
        if deadline is None:
            counts["missing_deadline"] += 1
            reasons.append("Missing or invalid deadline")
        if not complete:
            if deadline is not None and deadline < today:
                counts["overdue"] += 1
                team[assignee]["overdue"] += 1
                reasons.append("Overdue")
            elif deadline == today:
                counts["due_today"] += 1
                reasons.append("Due today")
            elif deadline is not None and today < deadline <= soon:
                counts["due_soon"] += 1
                reasons.append("Due within 3 days")
            if assignee == UNASSIGNED:
                counts["unassigned"] += 1
                reasons.append("Unassigned")
            if priority.casefold() == "high":
                counts["high_priority"] += 1
                reasons.append("High priority")
        if reasons:
            attention.append({
                "ID": _text(item.get("ID")),
                "Work": _text(item.get("Work")),
                "Category": category,
                "Assigned To": assignee,
                "Deadline": deadline.isoformat() if deadline else "",
                "Priority": priority,
                "Status": status if known else "Unknown",
                "Reasons": reasons,
            })
    attention.sort(key=lambda row: (
        "Overdue" not in row["Reasons"],
        "Due today" not in row["Reasons"],
        "High priority" not in row["Reasons"],
        row["Deadline"] or "9999-12-31",
        row["ID"],
    ))
    return {
        "as_of": today.isoformat(),
        "start": start.isoformat() if start else None,
        "end": end.isoformat() if end else None,
        "counts": dict(counts),
        "completion_rate": round(100 * counts["completed"] / counts["total"], 1) if counts["total"] else None,
        "status_counts": {s: status_counts[s] for s in (*STATUSES, "Unknown")},
        "category_counts": dict(sorted(categories.items())),
        "team": [{"Assigned To": name, **dict(values)} for name, values in sorted(team.items(), key=lambda x: x[0].casefold())],
        "attention": attention,
        "excluded_undated": excluded_undated,
    }


def executive_summary(report):
    """Deterministic plain-text summary; no AI model or unsupported claims."""
    c = report["counts"]
    scope = "All task records"
    if report["start"] or report["end"]:
        scope = "Deadline window: " + (report["start"] or "Any earlier date") + " to " + (report["end"] or "Any later date")
    rate = "N/A (no records)" if report["completion_rate"] is None else f'{report["completion_rate"]:.1f}%'
    return "\n".join([
        f'Workflow snapshot as of {report["as_of"]}',
        scope,
        f'Total: {c["total"]}; completed: {c["completed"]}; open: {c["open"]}; completion rate: {rate}.',
        f'Overdue open: {c["overdue"]}; due today: {c["due_today"]}; due in next 3 days: {c["due_soon"]}.',
        f'Unassigned open: {c["unassigned"]}; high-priority open: {c["high_priority"]}.',
        f'Attention items: {len(report["attention"])} (unique records; reasons may overlap).',
        f'Data quality: {c["missing_deadline"]} invalid/missing deadlines, {c["unknown_status"]} unknown statuses, {report["excluded_undated"]} undated records outside deadline filter.',
        "Snapshot of current statuses; not a history of completed or created work.",
    ])


def _csv_cell(value):
    """Prevent spreadsheet formula injection from user-entered text."""
    if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
        return "'" + value
    return value


def attention_csv(report):
    """Export only the rows in the current report as UTF-8 CSV text."""
    output = io.StringIO(newline="")
    fields = ("ID", "Work", "Category", "Assigned To", "Deadline", "Priority", "Status", "Reasons")
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in report["attention"]:
        writer.writerow({key: _csv_cell("; ".join(row[key]) if key == "Reasons" else row[key]) for key in fields})
    return output.getvalue()
