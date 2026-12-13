"""Read-only deadline dashboard and account-scoped artwork history adapter."""
from collections import defaultdict
from datetime import date

from artwork_engine import ArtworkEvent, current_state
from deadline_engine import build_alerts, SEVERITIES

PAGE_SIZE = 500
CHUNK_SIZE = 50


def _open_task_ids(tasks):
    return sorted({str(task["ID"]) for task in tasks if task.get("Status") != "Completed"})


def read_artwork_stages(client, owner, tasks):
    """Read scoped event histories in batches; validate owner, IDs and sequence."""
    if not owner:
        raise PermissionError("An authenticated owner is required.")
    owner = str(owner)
    ids = _open_task_ids(tasks)
    stages = {}
    for start in range(0, len(ids), CHUNK_SIZE):
        chunk = ids[start:start + CHUNK_SIZE]
        allowed = set(chunk)
        grouped = defaultdict(list)
        offset = 0
        while True:
            rows = (client.table("artwork_events")
                    .select("task_id,user_id,sequence,revision,action,stage,created_at,note,reference,confirmed")
                    .eq("user_id", owner).in_("task_id", chunk)
                    .order("task_id").order("sequence")
                    .range(offset, offset + PAGE_SIZE - 1).execute().data or [])
            for row in rows:
                tid = str(row["task_id"])
                if str(row["user_id"]) != owner or tid not in allowed:
                    raise PermissionError("Artwork data is outside the authorized task scope.")
                grouped[tid].append(row)
            if len(rows) < PAGE_SIZE:
                break
            offset += PAGE_SIZE
        for tid, history_rows in grouped.items():
            if [r["sequence"] for r in history_rows] != list(range(1, len(history_rows) + 1)):
                raise ValueError("Artwork history has missing or duplicate records.")
            history = tuple(ArtworkEvent(
                task_id=tid, revision=r["revision"], action=r["action"],
                stage=r["stage"], timestamp=r["created_at"], note=r["note"],
                reference=r["reference"], confirmed=r["confirmed"],
            ) for r in history_rows)
            stages[tid] = current_state(tid, history).stage
    return stages


def guest_artwork_stages(tasks, histories):
    """Ignore stale guest histories not in the current guest task list."""
    return {tid: current_state(tid, histories[tid]).stage
            for tid in _open_task_ids(tasks) if tid in histories}


def display_rows(report, severity):
    return [{**a, "Reasons": "; ".join(a["Reasons"]),
             "Suggested actions": "; ".join(a["Suggested actions"])}
            for a in report["alerts"] if severity == "All" or a["Severity"] == severity]


def show_deadline_alerts(st, tasks, is_guest, user, get_client):
    with st.expander("Intelligent Deadline Management and Workflow Alerts | v0.8", expanded=True):
        st.caption("Read-only, explainable rules. Nothing is assigned, approved, rescheduled or sent automatically. This is a current task snapshot, not a delivery prediction.")
        settings = st.columns(3)
        today = settings[0].date_input("Alert reference date", value=date.today(), key="v08_date")
        lookahead = settings[1].number_input("Look ahead (days)", min_value=1, max_value=30, value=3, step=1, key="v08_horizon")
        threshold = settings[2].number_input("Workload warning (tasks)", min_value=1, max_value=100, value=3, step=1, key="v08_threshold")
        include_artwork = st.checkbox("Include current artwork review stages", value=True, key="v08_artwork")
        stages = {}
        if include_artwork:
            try:
                if is_guest:
                    stages = guest_artwork_stages(tasks, st.session_state.get("guest_artwork", {}))
                elif user is not None:
                    stages = read_artwork_stages(get_client(), user.id, tasks)
                else:
                    raise PermissionError("Sign in required.")
            except Exception:
                st.warning("Artwork review stages are unavailable; alerts use current task statuses only. Other features remain available.")
        try:
            report = build_alerts(tasks, today=today, lookahead=lookahead,
                                  capacity_warning=threshold, artwork_stages=stages)
        except (ValueError, TypeError, OverflowError):
            st.error("Unable to build alerts. Check task IDs and alert settings.")
            return
        st.caption(f"Alert window: {report['as_of']} through {report['horizon_end']} (includes overdue work). Completed tasks are excluded. Workload is a task count, not work hours or actual availability.")
        metrics = st.columns(3)
        for col, level in zip(metrics, SEVERITIES):
            col.metric(f"{level} alerts", report["counts"][level])
        st.subheader("Prioritized Action Queue")
        severity = st.selectbox("Filter alert severity", ["All", *SEVERITIES], key="v08_severity")
        rows = display_rows(report, severity)
        if rows:
            st.dataframe(rows, hide_index=True)
        else:
            st.info("No alerts match this selection.")
        st.subheader("Workload Pressure Warnings")
        if report["workload_warnings"]:
            st.dataframe([{**row, "Task IDs": ", ".join(row["Task IDs"])}
                          for row in report["workload_warnings"]], hide_index=True)
        else:
            st.info("No assignee reaches the selected workload warning threshold.")
        st.caption("Review suggested actions with a human before making changes in the original workflow controls.")
