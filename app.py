
from pathlib import Path
from datetime import date

import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Open Creative Workflow AI",
    page_icon="📋",
    layout="wide"
)

STATUSES = [
    "Pending", "Assigned", "In Progress",
    "Proof Sent", "Completed"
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
    "ID", "Work", "Category", "Assigned To",
    "Deadline", "Priority", "Status"
]

SAMPLE_FILE = (
    Path(__file__).parent / "data" / "sample_tasks.csv"
)

if "tasks" not in st.session_state:
    st.session_state.tasks = []

st.title("Open Creative Workflow AI")
st.caption("Creative Work Tracker | v0.2")

st.info(
    "Public prototype. Use fictional data only. "
    "Records are stored temporarily in your session."
)

def validate_data(df):
    missing = set(COLUMNS) - set(df.columns)

    if missing:
        raise ValueError(
            "Missing columns: " + ", ".join(sorted(missing))
        )

    df = df[COLUMNS].fillna("").copy()

    if df["Work"].astype(str).str.strip().eq("").any():
        raise ValueError("Work descriptions cannot be empty.")

    if not df["Status"].isin(STATUSES).all():
        raise ValueError("Invalid work status found.")

    if not df["Priority"].isin(PRIORITIES).all():
        raise ValueError("Invalid priority found.")

    dates = pd.to_datetime(
        df["Deadline"], errors="coerce"
    )

    if dates.isna().any():
        raise ValueError("Invalid deadline found.")

    df["Deadline"] = dates.dt.strftime("%Y-%m-%d")
    df["ID"] = range(1, len(df) + 1)

    return df.to_dict("records")


with st.sidebar:
    st.header("Data Management")

    st.caption(
        "Loading demo data or importing CSV "
        "will replace the current work list."
    )

    confirm = st.checkbox(
        "Allow replacement of current records"
    )

    if st.button("Load Demo Data", disabled=not confirm):
        try:
            sample = pd.read_csv(SAMPLE_FILE)
            st.session_state.tasks = validate_data(sample)
            st.success("Demo data loaded.")
        except Exception as error:
            st.error(str(error))

    uploaded = st.file_uploader(
        "Import CSV", type=["csv"]
    )

    if st.button(
        "Import Work Records",
        disabled=uploaded is None or not confirm
    ):
        try:
            imported = pd.read_csv(uploaded)
            st.session_state.tasks = validate_data(imported)
            st.success("CSV imported successfully.")
        except Exception as error:
            st.error(str(error))

    if st.button("Clear All Data", disabled=not confirm):
        st.session_state.tasks = []
        st.success("Work records cleared.")


with st.expander("Create a Work Request"):
    with st.form("new_task", clear_on_submit=True):
        work = st.text_input("Work description")
        category = st.selectbox("Category", CATEGORIES)
        assignee = st.text_input("Assigned to")
        deadline = st.date_input("Deadline")
        priority = st.selectbox("Priority", PRIORITIES)

        if st.form_submit_button("Add Work"):
            if not work.strip():
                st.warning("Enter a work description.")
            else:
                next_id = max(
                    [t["ID"] for t in st.session_state.tasks],
                    default=0
                ) + 1

                st.session_state.tasks.append({
                    "ID": next_id,
                    "Work": work.strip(),
                    "Category": category,
                    "Assigned To": assignee.strip(),
                    "Deadline": str(deadline),
                    "Priority": priority,
                    "Status": (
                        "Assigned" if assignee.strip()
                        else "Pending"
                    )
                })

                st.success("Work added successfully.")


tasks = st.session_state.tasks

if tasks:
    with st.expander("Update Work Status"):
        task_id = st.selectbox(
            "Select work",
            [t["ID"] for t in tasks],
            format_func=lambda i: next(
                f'{t["ID"]}: {t["Work"]}'
                for t in tasks if t["ID"] == i
            )
        )

        selected = next(
            t for t in tasks if t["ID"] == task_id
        )

        new_assignee = st.text_input(
            "Assigned to",
            value=selected["Assigned To"],
            key=f"assignee_{task_id}"
        )

        new_status = st.selectbox(
            "New status",
            STATUSES,
            index=STATUSES.index(selected["Status"]),
            key=f"status_{task_id}"
        )

        if st.button("Save Changes"):
            selected["Assigned To"] = new_assignee.strip()
            selected["Status"] = new_status
            st.success("Work updated successfully.")

    df = pd.DataFrame(tasks, columns=COLUMNS)

    df["Assigned To"] = df["Assigned To"].replace(
        "", "Unassigned"
    )

    deadlines = pd.to_datetime(
        df["Deadline"], errors="coerce"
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
        ["All"] + sorted(df["Assigned To"].unique().tolist())
    )

    category = f2.selectbox(
        "Category",
        ["All"] + sorted(df["Category"].unique().tolist())
    )

    status = f3.selectbox(
        "Status", ["All"] + STATUSES
    )

    priority = f4.selectbox(
        "Priority", ["All"] + PRIORITIES
    )

    search = st.text_input("Search work descriptions")
    overdue_only = st.checkbox("Show overdue works only")

    filtered = df.copy()

    for column, value in [
        ("Assigned To", person),
        ("Category", category),
        ("Status", status),
        ("Priority", priority)
    ]:
        if value != "All":
            filtered = filtered[filtered[column] == value]

    if search.strip():
        filtered = filtered[
            filtered["Work"].str.contains(
                search, case=False, regex=False, na=False
            )
        ]

    if overdue_only:
        filtered = filtered[filtered["Overdue"]]

    st.subheader("Workflow Dashboard")

    total = len(filtered)
    completed = int(
        (filtered["Status"] == "Completed").sum()
    )
    overdue = int(filtered["Overdue"].sum())

    rate = completed / total * 100 if total else 0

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
                    lambda s: (s == "Completed").sum()
                ),
                Overdue=("Overdue", "sum")
            )
        )

        summary["Remaining"] = (
            summary["Total"] - summary["Completed"]
        )

        summary["Completion %"] = (
            summary["Completed"] / summary["Total"] * 100
        ).round(1)

        st.dataframe(summary)

        st.subheader("Work List")
        st.dataframe(filtered, hide_index=True)

        st.download_button(
            "Download Work Report",
            filtered.to_csv(index=False).encode("utf-8"),
            "creative_work_report.csv",
            "text/csv"
        )

        st.download_button(
            "Download Team Summary",
            summary.to_csv().encode("utf-8"),
            "team_summary.csv",
            "text/csv"
        )

    else:
        st.warning("No work records match your filters.")

else:
    st.info(
        "Create a work request or load demo data "
        "from the sidebar to begin."
    )

st.divider()
st.caption("Open Creative Workflow AI | MIT License")
