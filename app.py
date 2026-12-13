
from pathlib import Path
from datetime import date

import streamlit as st
import pandas as pd

from auth import (
    get_client,
    get_user,
    logout,
    show_authentication
)

from database import (
    get_tasks,
    create_task,
    update_task,
    delete_task
)


st.set_page_config(
    page_title="Open Creative Workflow AI",
    page_icon="📋",
    layout="wide"
)

STATUSES = [
    "Pending",
    "Assigned",
    "In Progress",
    "Proof Sent",
    "Completed"
]

CATEGORIES = [
    "Social Media Design",
    "Artwork",
    "Packaging Design",
    "Photography",
    "Video Editing",
    "Website Design",
    "Other"
]

PRIORITIES = ["Low", "Medium", "High"]

COLUMNS = [
    "ID",
    "Work",
    "Category",
    "Assigned To",
    "Deadline",
    "Priority",
    "Status"
]

SAMPLE_FILE = (
    Path(__file__).parent
    / "data"
    / "sample_tasks.csv"
)


# -----------------------------
# Authentication
# -----------------------------

if "guest_mode" not in st.session_state:
    st.session_state.guest_mode = False

if "guest_tasks" not in st.session_state:
    st.session_state.guest_tasks = []




try:
    user = get_user()
except Exception as error:
    st.error("Database connection unavailable.")
    st.warning(f"Error type: {type(error).__name__}")

    attribute = getattr(error, "name", None)
    obj = getattr(error, "obj", None)

    if isinstance(attribute, str) and attribute.isidentifier():
        st.code(f"Missing attribute: {attribute}")

    st.code(f"Object type: {type(obj).__name__}")
    st.stop()




if user is None and not st.session_state.guest_mode:
    show_authentication()
    st.stop()

is_guest = user is None

st.title("Open Creative Workflow AI")
st.caption("Creative Work Tracker | v0.3")

if is_guest:
    st.info(
        "Guest mode: records are temporary. "
        "Use fictional data only."
    )
else:
    st.success(
        "Private workspace: records are saved "
        "to your account."
    )


# -----------------------------
# Data validation
# -----------------------------

def validate_data(df):
    missing = set(COLUMNS) - set(df.columns)

    if missing:
        raise ValueError(
            "Missing columns: "
            + ", ".join(sorted(missing))
        )

    if len(df) > 500:
        raise ValueError(
            "Import a maximum of 500 records at a time."
        )

    df = df[COLUMNS].fillna("").copy()

    for column in [
        "Work", "Category", "Assigned To",
        "Priority", "Status"
    ]:
        df[column] = (
            df[column].astype(str).str.strip()
        )

    if df["Work"].eq("").any():
        raise ValueError(
            "Work descriptions cannot be empty."
        )

    if df["Category"].eq("").any():
        raise ValueError(
            "Categories cannot be empty."
        )

    if not df["Status"].isin(STATUSES).all():
        raise ValueError("Invalid work status.")

    if not df["Priority"].isin(PRIORITIES).all():
        raise ValueError("Invalid priority.")

    dates = pd.to_datetime(
        df["Deadline"], errors="coerce"
    )

    if dates.isna().any():
        raise ValueError("Invalid deadline.")

    df["Deadline"] = dates.dt.strftime("%Y-%m-%d")
    df["ID"] = range(1, len(df) + 1)

    return df.to_dict("records")


# -----------------------------
# Storage operations
# -----------------------------

def read_records():
    if is_guest:
        return st.session_state.guest_tasks

    records = get_tasks()

    return [
        {
            "ID": task["id"],
            "Work": task["work"],
            "Category": task["category"],
            "Assigned To": task["assigned_to"],
            "Deadline": task["deadline"],
            "Priority": task["priority"],
            "Status": task["status"]
        }
        for task in records
    ]


def add_record(
    work,
    category,
    assignee,
    deadline,
    priority
):
    status = (
        "Assigned" if assignee.strip()
        else "Pending"
    )

    if is_guest:
        tasks = st.session_state.guest_tasks

        next_id = max(
            [t["ID"] for t in tasks],
            default=0
        ) + 1

        tasks.append({
            "ID": next_id,
            "Work": work.strip(),
            "Category": category,
            "Assigned To": assignee.strip(),
            "Deadline": str(deadline),
            "Priority": priority,
            "Status": status
        })

    else:
        create_task(
            work,
            category,
            assignee,
            deadline,
            priority,
            status
        )


def save_record(task_id, assignee, status):
    if is_guest:
        for task in st.session_state.guest_tasks:
            if task["ID"] == task_id:
                task["Assigned To"] = assignee.strip()
                task["Status"] = status
                return

        raise ValueError("Task not found.")

    else:
        update_task(
            task_id,
            assignee,
            status
        )


def remove_record(task_id):
    if is_guest:
        st.session_state.guest_tasks = [
            task
            for task in st.session_state.guest_tasks
            if task["ID"] != task_id
        ]
    else:
        delete_task(task_id)


def import_records(records):
    if is_guest:
        st.session_state.guest_tasks = records
        return

    if not records:
        return

    payload = [
        {
            "user_id": user.id,
            "work": task["Work"],
            "category": task["Category"],
            "assigned_to": task["Assigned To"],
            "deadline": task["Deadline"],
            "priority": task["Priority"],
            "status": task["Status"]
        }
        for task in records
    ]

    get_client().table("tasks").insert(
        payload
    ).execute()


# -----------------------------
# Sidebar
# -----------------------------

with st.sidebar:
    st.header("Workspace")

    if is_guest:
        st.caption("Guest demonstration")

        if st.button("Sign In / Register"):
            st.session_state.clear()
            st.rerun()

    else:
        st.write(user.email)

        if st.button("Sign Out"):
            try:
                logout()
            except Exception:
                st.session_state.clear()

            st.rerun()

    st.divider()
    st.header("Data Management")

    if is_guest:
        st.caption(
            "Importing or loading demo data "
            "replaces guest records."
        )
    else:
        st.caption(
            "Importing or loading demo data "
            "adds records to your workspace. "
            "Repeated imports may create duplicates."
        )

    confirm = st.checkbox(
        "Confirm data import"
    )

    if st.button(
        "Load Demo Data",
        disabled=not confirm
    ):
        try:
            sample = pd.read_csv(SAMPLE_FILE)
            records = validate_data(sample)
            import_records(records)
            st.success("Demo data loaded.")
        except Exception:
            st.error("Unable to load demo data.")

    uploaded = st.file_uploader(
        "Import CSV",
        type=["csv"]
    )

    if st.button(
        "Import Work Records",
        disabled=uploaded is None or not confirm
    ):
        try:
            if uploaded.size > 2_000_000:
                raise ValueError(
                    "CSV must be smaller than 2 MB."
                )

            imported = pd.read_csv(uploaded)
            records = validate_data(imported)
            import_records(records)

            st.success("CSV imported successfully.")

        except ValueError as error:
            st.error(str(error))

        except Exception:
            st.error("Unable to import records.")

    if is_guest:
        clear_confirm = st.checkbox(
            "Confirm clearing guest data"
        )

        if st.button(
            "Clear All Guest Data",
            disabled=not clear_confirm
        ):
            st.session_state.guest_tasks = []
            st.success("Guest records cleared.")


# -----------------------------
# Create work
# -----------------------------

with st.expander("Create a Work Request"):
    with st.form(
        "new_task",
        clear_on_submit=True
    ):
        work = st.text_input("Work description")

        category = st.selectbox(
            "Category", CATEGORIES
        )

        assignee = st.text_input("Assigned to")

        deadline = st.date_input("Deadline")

        priority = st.selectbox(
            "Priority",
            PRIORITIES,
            index=1
        )

        if st.form_submit_button("Add Work"):
            if not work.strip():
                st.warning(
                    "Enter a work description."
                )
            else:
                try:
                    add_record(
                        work,
                        category,
                        assignee,
                        deadline,
                        priority
                    )

                    st.success(
                        "Work added successfully."
                    )

                except Exception:
                    st.error(
                        "Unable to save the work record."
                    )


# -----------------------------
# Retrieve work records
# -----------------------------

try:
    tasks = read_records()
except Exception:
    st.error(
        "Unable to retrieve your work records. "
        "Try signing in again."
    )
    st.stop()


# -----------------------------
# Update and delete work
# -----------------------------

if tasks:
    with st.expander("Update Work Status"):
        task_id = st.selectbox(
            "Select work",
            [t["ID"] for t in tasks],
            format_func=lambda i: next(
                t["Work"]
                for t in tasks
                if t["ID"] == i
            )
        )

        selected = next(
            t for t in tasks
            if t["ID"] == task_id
        )

        with st.form(f"edit_{task_id}"):
            new_assignee = st.text_input(
                "Assigned to",
                value=selected["Assigned To"]
            )

            new_status = st.selectbox(
                "New status",
                STATUSES,
                index=STATUSES.index(
                    selected["Status"]
                )
            )

            if st.form_submit_button("Save Changes"):
                try:
                    save_record(
                        task_id,
                        new_assignee,
                        new_status
                    )

                    st.session_state.notice = (
                        "Work updated successfully."
                    )

                    st.rerun()

                except Exception:
                    st.error(
                        "Unable to update this work."
                    )

    with st.expander("Delete a Work Record"):
        delete_id = st.selectbox(
            "Select work to delete",
            [t["ID"] for t in tasks],
            format_func=lambda i: next(
                t["Work"]
                for t in tasks
                if t["ID"] == i
            ),
            key="delete_task"
        )

        confirm_delete = st.checkbox(
            "I understand this record will be deleted.",
            key=f"confirm_delete_{delete_id}"
        )

        if st.button(
            "Delete Work",
            disabled=not confirm_delete
        ):
            try:
                remove_record(delete_id)

                st.session_state.notice = (
                    "Work deleted successfully."
                )

                st.rerun()

            except Exception:
                st.error("Unable to delete work.")


if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))


# -----------------------------
# Dashboard and filters
# -----------------------------

if tasks:
    df = pd.DataFrame(
        tasks,
        columns=COLUMNS
    )

    df["Assigned To"] = df[
        "Assigned To"
    ].replace("", "Unassigned")

    deadlines = pd.to_datetime(
        df["Deadline"],
        errors="coerce"
    )

    df["Overdue"] = (
        (deadlines < pd.Timestamp(date.today()))
        & (df["Status"] != "Completed")
    )

    st.divider()
    st.subheader("Workflow Filters")

    f1, f2, f3, f4 = st.columns(4)

    person = f1.selectbox(
        "Assigned to",
        ["All"] + sorted(
            df["Assigned To"].unique().tolist()
        )
    )

    category = f2.selectbox(
        "Category",
        ["All"] + sorted(
            df["Category"].unique().tolist()
        )
    )

    status = f3.selectbox(
        "Status",
        ["All"] + STATUSES
    )

    priority = f4.selectbox(
        "Priority",
        ["All"] + PRIORITIES
    )

    search = st.text_input(
        "Search work descriptions"
    )

    overdue_only = st.checkbox(
        "Show overdue works only"
    )

    filtered = df.copy()

    for column, value in [
        ("Assigned To", person),
        ("Category", category),
        ("Status", status),
        ("Priority", priority)
    ]:
        if value != "All":
            filtered = filtered[
                filtered[column] == value
            ]

    if search.strip():
        filtered = filtered[
            filtered["Work"].str.contains(
                search,
                case=False,
                regex=False,
                na=False
            )
        ]

    if overdue_only:
        filtered = filtered[
            filtered["Overdue"]
        ]

    st.subheader("Workflow Dashboard")

    total = len(filtered)

    completed = int(
        (filtered["Status"] == "Completed").sum()
    )

    overdue = int(
        filtered["Overdue"].sum()
    )

    rate = (
        completed / total * 100
        if total else 0
    )

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Works", total)
    c2.metric("Completed", completed)
    c3.metric("Remaining", total - completed)
    c4.metric("Overdue", overdue)
    c5.metric("Completion Rate", f"{rate:.1f}%")

    if not filtered.empty:
        left, right = st.columns(2)

        with left:
            st.subheader("Work Status")

            st.bar_chart(
                filtered["Status"].value_counts()
            )

        with right:
            st.subheader("Work Categories")

            st.bar_chart(
                filtered["Category"].value_counts()
            )

        st.subheader("Team Workload Summary")

        summary = (
            filtered.groupby("Assigned To")
            .agg(
                Total=("ID", "count"),
                Completed=(
                    "Status",
                    lambda s: (
                        s == "Completed"
                    ).sum()
                ),
                Overdue=("Overdue", "sum")
            )
        )

        summary["Remaining"] = (
            summary["Total"]
            - summary["Completed"]
        )

        summary["Completion %"] = (
            summary["Completed"]
            / summary["Total"]
            * 100
        ).round(1)

        st.dataframe(summary)

        st.subheader("Work List")

        st.dataframe(
            filtered,
            hide_index=True
        )

        # Protect exported text against
        # spreadsheet formula injection.

        def safe_csv(frame, index=False):
            output = frame.copy()

            def sanitize(value):
                if isinstance(value, str):
                    if value.lstrip().startswith(
                        ("=", "+", "-", "@")
                    ) or value.startswith(
                        ("\t", "\r", "\n")
                    ):
                        return "'" + value
                return value

            for col in output.columns:
                output[col] = output[col].map(
                    sanitize
                )

            if index:
                output.index = output.index.map(
                    sanitize
                )

            return output.to_csv(
                index=index
            ).encode("utf-8")

        st.download_button(
            "Download Work Report",
            safe_csv(filtered),
            "creative_work_report.csv",
            "text/csv"
        )

        st.download_button(
            "Download Team Summary",
            safe_csv(summary, index=True),
            "team_summary.csv",
            "text/csv"
        )

    else:
        st.warning(
            "No work records match your filters."
        )

else:
    st.info(
        "Create a work request or load demo data "
        "from the sidebar to begin."
    )


st.divider()

st.caption(
    "Open Creative Workflow AI | "
    "v0.3 | MIT License"
)


# v0.4 local AI assistant: suggestions never write to storage.
from creative_classifier import suggest

with st.expander("AI Work Request Assistant | v0.4", expanded=True):
    st.caption("Local text classification. Review all suggestions before saving. No external AI API is used.")
    description = st.text_area("Describe the work you need", max_chars=1000, key="ai_description")
    if st.button("Analyze Work Request", key="ai_analyze"):
        try:
            result = suggest(description)
            st.session_state.ai_draft = (description, result)
            st.session_state.ai_revision = st.session_state.get("ai_revision", 0) + 1
        except ValueError as error:
            st.session_state.pop("ai_draft", None)
            st.warning(str(error))

    draft = st.session_state.get("ai_draft")
    if draft and draft[0] != description:
        st.session_state.pop("ai_draft", None)
        draft = None
    if draft:
        original, result = draft
        revision = st.session_state.ai_revision
        st.write("Recommended category:", result["category"])
        st.write("Recommended professional role:", result["role"])
        st.caption("Matched terms: " + (", ".join(result["matched_terms"]) or "None; review manually"))
        st.caption("Priority defaults to Medium; the model does not predict urgency.")
        with st.form(f"ai_review_{revision}"):
            reviewed_work = st.text_area("Review work description", value=original, max_chars=1000)
            reviewed_category = st.selectbox("Review category", CATEGORIES, index=CATEGORIES.index(result["category"]))
            reviewed_assignee = st.text_input("Assign to (optional; human selection)")
            reviewed_deadline = st.date_input("Review deadline")
            reviewed_priority = st.selectbox("Review priority", PRIORITIES, index=1)
            approved = st.checkbox("I have reviewed and approve creating this work request.")
            submitted = st.form_submit_button("Approve and Create Work")
            if submitted:
                if not approved:
                    st.warning("Human approval is required. No work was created.")
                elif not reviewed_work.strip():
                    st.warning("Enter a work description.")
                else:
                    try:
                        add_record(reviewed_work, reviewed_category, reviewed_assignee, reviewed_deadline, reviewed_priority)
                    except Exception:
                        st.error("Unable to save the work record.")
                    else:
                        st.session_state.pop("ai_draft", None)
                        st.session_state.notice = "Approved AI-assisted work added successfully."
                        st.rerun()
        if st.button("Discard AI Draft", key="ai_discard"):
            st.session_state.pop("ai_draft", None)
            st.rerun()
