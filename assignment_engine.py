"""Explainable, local task-assignment recommendations (v0.5).

This module has no I/O and never creates or changes records. Capacity is a
manager-defined count of simultaneous unfinished tasks, not an hours estimate.
"""
from dataclasses import dataclass
from datetime import date

CATEGORIES = (
    "Social Media Design", "Artwork", "Packaging Design",
    "Photography", "Video Editing", "Website Design", "Other",
)
PRIORITIES = {"Low", "Medium", "High"}


@dataclass(frozen=True)
class Profile:
    name: str
    skills: tuple[str, ...]
    capacity: int
    available: bool = True


# Fictional demonstration profiles only. No real employee records.
DEMO_PROFILES = (
    Profile("Demo Designer A", ("Packaging Design", "Artwork"), 4),
    Profile("Demo Designer B", ("Packaging Design", "Social Media Design"), 3),
    Profile("Demo Designer C", ("Social Media Design", "Artwork"), 4),
    Profile("Demo Photographer", ("Photography",), 3),
    Profile("Demo Video Editor", ("Video Editing",), 3),
    Profile("Demo Web Designer", ("Website Design",), 4),
)


def recommend(category, deadline, priority, profiles, tasks, *, today=None):
    """Return ranked eligible candidates and explicit exclusion reasons.

    Use only tasks from the current workspace. Unknown categories, past
    deadlines and exhausted capacity yield no recommendation. For urgent
    work (High priority or due within two days), require no active task due
    on or before the proposed deadline, including overdue tasks.
    """
    today = today or date.today()
    if category not in CATEGORIES or priority not in PRIORITIES:
        raise ValueError("Select a supported category and priority.")
    if not isinstance(deadline, date) or not isinstance(today, date):
        raise ValueError("Use calendar dates for deadlines.")
    if category == "Other":
        return {"ranked": [], "excluded": [], "message": "Uncertain category: review manually."}
    if deadline < today:
        return {"ranked": [], "excluded": [], "message": "Past deadline: review manually."}

    profiles = tuple(profiles)
    tasks = tuple(tasks)
    names = [p.name.strip().casefold() for p in profiles]
    if any(not name for name in names) or len(names) != len(set(names)):
        raise ValueError("Profiles must have unique, nonempty names.")
    if any(type(p.capacity) is not int or p.capacity < 1 for p in profiles):
        raise ValueError("Each capacity must be a positive integer.")
    urgent = priority == "High" or (deadline - today).days <= 2
    ranked, excluded = [], []

    for p, name in zip(profiles, names):
        active = [
            t for t in tasks
            if str(t.get("Assigned To") or "").strip().casefold() == name
            and t.get("Status") != "Completed"
        ]
        due = 0
        unknown = 0
        for t in active:
            try:
                task_date = date.fromisoformat(str(t.get("Deadline", "")))
                due += task_date <= deadline
            except ValueError:
                unknown += 1

        reason = None
        if not p.available:
            reason = "Unavailable"
        elif category not in p.skills:
            reason = "Skill does not match"
        elif len(active) >= p.capacity:
            reason = "At capacity"
        elif urgent and (due or unknown):
            reason = "Urgent request conflicts with existing or unknown deadlines"

        if reason:
            excluded.append({"name": p.name, "reason": reason})
            continue

        ranked.append({
            "name": p.name,
            "active": len(active),
            "capacity": p.capacity,
            "free_slots": p.capacity - len(active),
            "due_by_deadline": due,
            "unknown_deadlines": unknown,
            "utilization": len(active) / p.capacity,
            "reason": "Matching skill; available task slots",
        })

    ranked.sort(key=lambda r: (
        r["unknown_deadlines"], r["due_by_deadline"],
        r["utilization"], -r["free_slots"], r["name"].casefold(),
    ))
    return {
        "ranked": ranked,
        "excluded": excluded,
        "message": "Manager review required. Capacity is task counts, not delivery guarantees."
        if ranked else "No suitable candidate: leave unassigned and review manually.",
    }
