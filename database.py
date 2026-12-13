
from datetime import date

from auth import get_client, get_user


STATUSES = [
    "Pending",
    "Assigned",
    "In Progress",
    "Proof Sent",
    "Completed"
]

PRIORITIES = ["Low", "Medium", "High"]


def require_user():
    user = get_user()

    if user is None:
        raise PermissionError("Please sign in first.")

    return user


def get_tasks():
    user = require_user()
    client = get_client()

    records = []
    page_size = 500
    offset = 0

    while True:
        response = (
            client.table("tasks")
            .select("*")
            .eq("user_id", user.id)
            .order("created_at", desc=True)
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        batch = response.data or []
        if any(str(row.get("user_id")) != str(user.id) for row in batch):
            raise PermissionError("Task data is outside the authorized workspace.")
        records.extend(batch)

        if len(batch) < page_size:
            break

        offset += page_size

    return records


def create_task(
    work,
    category,
    assigned_to,
    deadline,
    priority,
    status=None
):
    user = require_user()
    client = get_client()

    work = work.strip()
    assigned_to = assigned_to.strip()
    category = category.strip()

    if not work:
        raise ValueError("Work description is required.")

    if not category:
        raise ValueError("Category is required.")

    if priority not in PRIORITIES:
        raise ValueError("Invalid priority.")

    if status is None:
        status = (
            "Assigned" if assigned_to else "Pending"
        )

    if status not in STATUSES:
        raise ValueError("Invalid status.")

    deadline = date.fromisoformat(str(deadline))

    task = {
        "user_id": user.id,
        "work": work,
        "category": category,
        "assigned_to": assigned_to,
        "deadline": deadline.isoformat(),
        "priority": priority,
        "status": status
    }

    response = (
        client.table("tasks")
        .insert(task)
        .execute()
    )

    return response.data


def update_task(
    task_id,
    assigned_to,
    status
):
    user = require_user()
    client = get_client()

    if status not in STATUSES:
        raise ValueError("Invalid status.")

    updates = {
        "assigned_to": assigned_to.strip(),
        "status": status
    }

    response = (
        client.table("tasks")
        .update(updates)
        .eq("id", task_id)
        .eq("user_id", user.id)
        .execute()
    )

    if not response.data:
        raise ValueError(
            "Task not found or access denied."
        )

    return response.data


def delete_task(task_id):
    user = require_user()
    client = get_client()

    response = (
        client.table("tasks")
        .delete()
        .eq("id", task_id)
        .eq("user_id", user.id)
        .execute()
    )

    if not response.data:
        raise ValueError(
            "Task not found or access denied."
        )

    return response.data


def get_dashboard_summary():
    tasks = get_tasks()

    total = len(tasks)

    completed = sum(
        task["status"] == "Completed"
        for task in tasks
    )

    in_progress = sum(
        task["status"] == "In Progress"
        for task in tasks
    )

    proof_sent = sum(
        task["status"] == "Proof Sent"
        for task in tasks
    )

    overdue = sum(
        date.fromisoformat(task["deadline"]) < date.today()
        and task["status"] != "Completed"
        for task in tasks
    )

    return {
        "total": total,
        "completed": completed,
        "remaining": total - completed,
        "in_progress": in_progress,
        "proof_sent": proof_sent,
        "overdue": overdue,
        "completion_rate": round(
            completed / total * 100, 1
        ) if total else 0
    }
