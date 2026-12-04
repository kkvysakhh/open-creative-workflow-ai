
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Open Creative Workflow AI",
    page_icon="📋",
    layout="wide"
)

st.title("Open Creative Workflow AI")
st.caption("Creative Work Tracker | v0.1")

STATUSES = [
    "Pending",
    "Assigned",
    "In Progress",
    "Proof Sent",
    "Completed"
]

if "tasks" not in st.session_state:
    st.session_state.tasks = []

st.subheader("Create a Work Request")

with st.form("new_task", clear_on_submit=True):
    work = st.text_input("Work description")

    category = st.selectbox(
        "Work category",
        [
            "Social Media Design",
            "Artwork",
            "Packaging Design",
            "Photography",
            "Video Editing",
            "Website Design",
            "Other"
        ]
    )

    assignee = st.text_input("Assigned to")
    deadline = st.date_input("Deadline")

    priority = st.selectbox(
        "Priority",
        ["Low", "Medium", "High"]
    )

    submitted = st.form_submit_button("Add Work")

    if submitted:
        if work.strip():
            st.session_state.tasks.append({
                "ID": len(st.session_state.tasks) + 1,
                "Work": work.strip(),
                "Category": category,
                "Assigned To": assignee.strip(),
                "Deadline": str(deadline),
                "Priority": priority,
                "Status": "Assigned" if assignee.strip()
                          else "Pending"
            })
            st.success("Work added successfully.")
        else:
            st.warning("Enter a work description.")

st.divider()
st.subheader("Workflow Dashboard")

tasks = st.session_state.tasks

total = len(tasks)
progress = sum(
    t["Status"] == "In Progress" for t in tasks
)
proof = sum(
    t["Status"] == "Proof Sent" for t in tasks
)
completed = sum(
    t["Status"] == "Completed" for t in tasks
)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Works", total)
c2.metric("In Progress", progress)
c3.metric("Proof Sent", proof)
c4.metric("Completed", completed)

if tasks:
    st.subheader("Update Work Status")

    task_id = st.selectbox(
        "Select work",
        options=[t["ID"] for t in tasks],
        format_func=lambda i: next(
            t["Work"] for t in tasks if t["ID"] == i
        )
    )

    selected_task = next(
        t for t in tasks if t["ID"] == task_id
    )

    new_status = st.selectbox(
        "New status",
        STATUSES,
        index=STATUSES.index(selected_task["Status"]),
        key=f"status_{task_id}"
    )

    if st.button("Update Status"):
        selected_task["Status"] = new_status
        st.rerun()

    df = pd.DataFrame(tasks)

    st.subheader("Work List")
    st.dataframe(df, use_container_width=True)

    st.subheader("Status Summary")
    st.bar_chart(
        df["Status"].value_counts()
    )

    st.download_button(
        "Download CSV Report",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="creative_work_report.csv",
        mime="text/csv"
    )
else:
    st.info("Add your first work request to begin.")

st.divider()
st.caption("Open-source project | MIT License")
