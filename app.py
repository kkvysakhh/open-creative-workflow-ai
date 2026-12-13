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




from session_guard import reset_for_identity

# Explicit guest mode is local-only and must not initialize Supabase.
user = None
auth_available = True
if not st.session_state.guest_mode:
    try:
        user = get_user()
    except Exception:
        # Missing or invalid config should not prevent an offline demo.
        auth_available = False

if reset_for_identity(st.session_state, getattr(user, "id", None)):
    st.rerun()

if user is None and not st.session_state.guest_mode:
    show_authentication(auth_available=auth_available)
    st.stop()

is_guest = user is None

st.title("Open Creative Workflow AI")
st.caption("Creative Work Tracker | v1.0 development preview")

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
        st.session_state.get("guest_artwork", {}).pop(str(task_id), None)
        st.session_state["artwork_epoch"] = st.session_state.get("artwork_epoch", 0) + 1
        st.session_state.guest_tasks = [
            task
            for task in st.session_state.guest_tasks
            if task["ID"] != task_id
        ]
    else:
        delete_task(task_id)


def import_records(records):
    if is_guest:
        st.session_state.pop("guest_artwork", None)
        st.session_state["artwork_epoch"] = st.session_state.get("artwork_epoch", 0) + 1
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
# Workspace onboarding
# -----------------------------
with st.expander("Quick start — how to use this workspace", expanded=is_guest and not st.session_state.guest_tasks):
    st.markdown(
        "1. Create a work request or load fictional demo data.\n"
        "2. Review task suggestions and assign work only after approval.\n"
        "3. Explore the workflow assistant, reports, deadline alerts and artwork history.\n"
        "4. Use the sidebar to import data; download reports from their corresponding panels."
    )
    if is_guest:
        st.caption("Demo records and artwork history are temporary. Loading demo data replaces existing guest records; it never writes to Supabase.")
        if not st.session_state.guest_tasks and st.button("Start with fictional demo data", key="v10_start_demo"):
            try:
                import_records(validate_data(pd.read_csv(SAMPLE_FILE)))
                st.session_state.notice = "Demo data loaded."
                st.rerun()
            except Exception:
                st.error("Unable to load the fictional demo data.")
    else:
        st.caption("Signed-in records are private to this account. Use demo data only if you intend to add fictional records to your workspace.")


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
            st.session_state.pop("guest_artwork", None)
            st.session_state["artwork_epoch"] = st.session_state.get("artwork_epoch", 0) + 1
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
# Intelligent task assignment (v0.5)
# -----------------------------

from assignment_engine import DEMO_PROFILES, Profile, recommend
from hashlib import sha256


def is_unassigned_pending(record):
    return (
        record.get("Status") == "Pending"
        and str(record.get("Assigned To") or "").strip().casefold()
        in ("", "unassigned")
    )


with st.expander("Intelligent Task Assignment | v0.5", expanded=True):
    st.caption("Explainable skill, workload and deadline matching. No automatic assignment or external AI API.")
    if is_guest:
        st.info("Guest demo uses six fictional team profiles. Only temporary guest tasks are affected.")
        assignment_profiles = DEMO_PROFILES
    else:
        st.caption("Configure your own team profiles for this session. Profiles are not stored in the database or shared with other accounts. Use matching assignee names from your work records.")
        profile_count = st.number_input("Number of team members", min_value=1, max_value=12, value=1, step=1, key="v05_profile_count")
        assignment_profiles = []
        for i in range(int(profile_count)):
            st.markdown(f"**Team member {i + 1}**")
            cols = st.columns(2)
            profile_name = cols[0].text_input("Name", max_chars=80, key=f"v05_name_{i}").strip()
            profile_skills = cols[1].multiselect("Skills", CATEGORIES[:-1], key=f"v05_skills_{i}")
            profile_capacity = cols[0].number_input("Maximum active tasks", min_value=1, max_value=100, value=4, step=1, key=f"v05_capacity_{i}")
            profile_available = cols[1].checkbox("Available", value=True, key=f"v05_available_{i}")
            if profile_name and profile_name.casefold() != "unassigned" and profile_skills:
                assignment_profiles.append(Profile(profile_name, tuple(profile_skills), int(profile_capacity), profile_available))
        if not assignment_profiles:
            st.info("Enter at least one team member name and skill to receive recommendations.")

    st.caption("Capacity counts unfinished tasks, not hours or actual delivery guarantees. Urgent requests require no active deadline conflicts. Review human availability before approving.")
    if assignment_profiles:
        st.dataframe([{"Team member": p.name, "Skills": ", ".join(p.skills), "Capacity": p.capacity, "Available": p.available} for p in assignment_profiles], hide_index=True)

    pending = [t for t in tasks if is_unassigned_pending(t)]
    if not pending:
        st.info("Create an unassigned Pending work request to receive an assignment recommendation. You can use the manual form above or the AI Work Request Assistant further down.")
    elif assignment_profiles:
        pending_by_id = {t["ID"]: t for t in pending}
        assignment_id = st.selectbox("Choose unassigned Pending work", [None] + list(pending_by_id), format_func=lambda i: "Choose a work request" if i is None else str(pending_by_id[i]["Work"]), key="v05_work")
        if assignment_id is not None:
            assignment_task = pending_by_id[assignment_id]
            try:
                assignment_deadline = date.fromisoformat(str(assignment_task["Deadline"]))
                recommendation = recommend(assignment_task["Category"], assignment_deadline, assignment_task["Priority"], assignment_profiles, tasks)
            except (ValueError, TypeError):
                st.warning("Check that the task has a supported category and valid deadline, and that profile names are unique.")
            else:
                st.write("Category:", assignment_task["Category"], "| Deadline:", str(assignment_deadline), "| Priority:", assignment_task["Priority"])
                st.caption(recommendation["message"])
                candidates = recommendation["ranked"]
                if candidates:
                    st.success("Recommended: " + candidates[0]["name"])
                    st.dataframe([{"Candidate": r["name"], "Active": r["active"], "Capacity": r["capacity"], "Free slots": r["free_slots"], "Due by deadline": r["due_by_deadline"], "Unknown deadlines": r["unknown_deadlines"]} for r in candidates], hide_index=True)
                    # A changed task, candidate list or profile configuration resets approval.
                    review_key = sha256(repr((assignment_task, assignment_profiles, recommendation)).encode()).hexdigest()[:20]
                    with st.form("v05_approval_" + review_key, clear_on_submit=True):
                        chosen = st.selectbox("Select candidate to assign", [""] + [r["name"] for r in candidates], format_func=lambda name: name or "Choose a candidate")
                        assignment_approved = st.checkbox("I have reviewed and approve this assignment.")
                        if st.form_submit_button("Approve and Assign Work"):
                            if not assignment_approved or not chosen:
                                st.warning("Choose a candidate and confirm human approval. No assignment was made.")
                            else:
                                try:
                                    fresh_tasks = read_records()
                                    current = next((t for t in fresh_tasks if t["ID"] == assignment_id), None)
                                    fresh = recommend(assignment_task["Category"], assignment_deadline, assignment_task["Priority"], assignment_profiles, fresh_tasks)
                                    if current != assignment_task or not is_unassigned_pending(current) or fresh != recommendation or chosen not in [r["name"] for r in fresh["ranked"]]:
                                        st.warning("Task or availability changed. Review the updated recommendation before assigning.")
                                    else:
                                        save_record(assignment_id, chosen, "Assigned")
                                        st.session_state.notice = "Human-approved assignment saved successfully."
                                        st.rerun()
                                except Exception:
                                    st.error("Unable to save the assignment. Please review and try again.")
                if recommendation["excluded"]:
                    st.markdown("**Why other candidates were excluded**")
                    st.dataframe(recommendation["excluded"], hide_index=True)


from workflow_assistant_ui import show_workflow_assistant

show_workflow_assistant(st, tasks, is_guest, user, get_client, assignment_profiles)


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


from artwork_ui import show_artwork

show_artwork(st, tasks, is_guest, user, get_client)

from deadline_ui import show_deadline_alerts

show_deadline_alerts(st, tasks, is_guest, user, get_client)

# -----------------------------
# Automated workflow reporting (v0.6)
# -----------------------------

from calendar import monthrange
from datetime import timedelta
from reporting_engine import build_report, executive_summary, attention_csv

with st.expander("Automated Workflow Reporting | v0.6", expanded=True):
    st.caption("Read-only report of the current workspace. Date ranges filter deadlines, not task creation or completion history. Nothing is sent automatically.")
    report_cols = st.columns(2)
    report_today = report_cols[0].date_input("Deadline reference date", value=date.today(), key="v06_reference")
    report_scope = report_cols[1].selectbox("Report deadline window", ["All deadlines", "Reference day", "Reference week", "Reference month", "Custom date range"], key="v06_scope")
    report_start = report_end = None
    if report_scope == "Reference day":
        report_start = report_end = report_today
    elif report_scope == "Reference week":
        report_start = report_today - timedelta(days=report_today.weekday())
        report_end = report_start + timedelta(days=6)
    elif report_scope == "Reference month":
        report_start = report_today.replace(day=1)
        report_end = report_today.replace(day=monthrange(report_today.year, report_today.month)[1])
    elif report_scope == "Custom date range":
        dates = st.columns(2)
        report_start = dates[0].date_input("Report start deadline", value=report_today, key="v06_start")
        report_end = dates[1].date_input("Report end deadline", value=report_today, key="v06_end")
    try:
        report = build_report(tasks, today=report_today, start=report_start, end=report_end)
    except ValueError as error:
        st.warning(str(error))
    else:
        c = report["counts"]
        st.caption("Deadline reference: " + report["as_of"] + " | " + (f"Inclusive deadline window: {report_start} to {report_end}" if report_start is not None else "All deadlines"))
        metrics = st.columns(4)
        metrics[0].metric("Report total", c["total"])
        metrics[1].metric("Report completed", c["completed"])
        metrics[2].metric("Report open", c["open"])
        rate = report["completion_rate"]
        metrics[3].metric("Report completion rate", "N/A" if rate is None else f"{rate:.1f}%")
        alerts = st.columns(5)
        alerts[0].metric("Overdue open", c["overdue"])
        alerts[1].metric("Due today", c["due_today"])
        alerts[2].metric("Due next 3 days", c["due_soon"])
        alerts[3].metric("Unassigned open", c["unassigned"])
        alerts[4].metric("High-priority open", c["high_priority"])
        if c["missing_deadline"] or c["unknown_status"] or report["excluded_undated"]:
            st.warning(f"Data quality: {c['missing_deadline']} missing/invalid deadlines, {c['unknown_status']} unknown statuses, {report['excluded_undated']} undated records excluded by the deadline filter.")
        st.markdown("**Executive Summary**")
        summary = executive_summary(report)
        st.text(summary)
        if c["total"]:
            charts = st.columns(2)
            with charts[0]:
                st.markdown("**Report Status Breakdown**")
                st.bar_chart(pd.Series(report["status_counts"], name="Tasks"))
            with charts[1]:
                st.markdown("**Report Category Breakdown**")
                st.bar_chart(pd.Series(report["category_counts"], name="Tasks"))
            st.markdown("**Report Team Workload**")
            st.dataframe(pd.DataFrame(report["team"]), hide_index=True)
        else:
            st.info("No task records match this deadline window.")
        st.markdown(f"**Works Requiring Attention ({len(report['attention'])})**")
        st.caption("One row per record. Multiple warning reasons are possible; alert counts can overlap.")
        if report["attention"]:
            attention_rows = [{**row, "Reasons": "; ".join(row["Reasons"])} for row in report["attention"]]
            st.dataframe(pd.DataFrame(attention_rows), hide_index=True)
        else:
            st.success("No attention items in this report window.")
        downloads = st.columns(2)
        downloads[0].download_button("Download Executive Summary", summary.encode("utf-8"), file_name=f"workflow_summary_{report['as_of']}.txt", mime="text/plain", key="v06_summary_download")
        downloads[1].download_button("Download Attention CSV", attention_csv(report).encode("utf-8"), file_name=f"workflow_attention_{report['as_of']}.csv", mime="text/csv", key="v06_attention_download")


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
    "v1.0 development preview | MIT License"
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
