"""Streamlit artwork panel; private persistence is available after migration."""
from dataclasses import asdict

from artwork_engine import ArtworkEvent, TRANSITIONS, current_state, transition

TABLE = "artwork_events"
LABELS = {
    "create_revision": "Create artwork revision",
    "submit_proof": "Submit proof",
    "request_changes": "Request changes",
    "approve_proof": "Approve proof",
    "record_delivery": "Record final delivery",
}


def read_history(client, owner, task_id):
    if not owner:
        raise PermissionError("An authenticated owner is required.")
    rows = []
    while True:
        batch = (client.table(TABLE).select("*").eq("user_id", owner)
                 .eq("task_id", task_id).order("sequence")
                 .range(len(rows), len(rows) + 499).execute().data or [])
        if any(str(row.get("user_id")) != str(owner) or str(row.get("task_id")) != str(task_id) for row in batch):
            raise PermissionError("Artwork data is outside the authorized workspace.")
        rows.extend(batch)
        if len(batch) < 500:
            break
    history = tuple(ArtworkEvent(
        task_id=str(row["task_id"]), revision=row["revision"],
        action=row["action"], stage=row["stage"], timestamp=row["created_at"],
        note=row["note"], reference=row["reference"], confirmed=row["confirmed"]
    ) for row in rows)
    if [row["sequence"] for row in rows] != list(range(1, len(rows) + 1)):
        raise ValueError("Artwork history has missing records.")
    current_state(task_id, history)
    return history


def append_event(client, owner, task_id, history, event):
    payload = asdict(event)
    payload.pop("timestamp")
    payload.update(user_id=owner, task_id=task_id, sequence=len(history) + 1)
    client.table(TABLE).insert(payload).execute()


def show_artwork(st, tasks, is_guest, user, get_client):
    with st.expander("Artwork and Approval Management | v0.7", expanded=True):
        st.caption("Track references and revisions; no files are uploaded. This workflow does not change task status.")
        if not tasks:
            st.info("Create a work request to start artwork tracking.")
            return
        by_id = {str(task["ID"]): task for task in tasks}
        selected = st.selectbox("Artwork work request", list(by_id),
                                format_func=lambda key: f'{by_id[key]["Work"]} — {key}',
                                key="artwork_task")
        task_id = by_id[selected]["ID"]
        if is_guest:
            st.caption("Guest artwork history is temporary. Use fictional data.")
            histories = st.session_state.setdefault("guest_artwork", {})
            history = histories.get(selected, ())
        else:
            st.caption("Private, account-scoped artwork history.")
            try:
                client = get_client()
                history = read_history(client, user.id, task_id)
            except Exception:
                st.info("Artwork storage is unavailable. The database migration may be pending. Other workspace features remain available.")
                return
        try:
            state = current_state(task_id, history)
        except ValueError:
            st.error("Unable to validate artwork history.")
            return
        st.write(f"Revision: {state.revision} | Stage: {state.stage}")
        if state.proof_reference:
            st.text("Proof: " + state.proof_reference)
        if state.feedback:
            st.text("Feedback: " + state.feedback)
        if state.delivery_reference:
            st.text("Delivery: " + state.delivery_reference)
        if history:
            st.dataframe([asdict(event) for event in history], hide_index=True)
        actions = list(TRANSITIONS[state.stage])
        if not actions:
            st.success("Final delivery recorded.")
            return
        scope = f"{'guest' if is_guest else user.id}_{selected}_{len(history)}_{st.session_state.get('artwork_epoch', 0)}"
        action = st.selectbox("Artwork action", actions, format_func=LABELS.get,
                              key=f"artwork_action_{scope}")
        with st.form(f"artwork_form_{scope}_{action}"):
            reference = st.text_input("Proof / delivery filename or reference", max_chars=500) if action in ("submit_proof", "record_delivery") else ""
            note = st.text_area("Feedback (required)" if action == "request_changes" else "Optional note", max_chars=2000)
            confirmed = st.checkbox("I reviewed this revision and confirm this action.")
            if st.form_submit_button("Confirm artwork action"):
                try:
                    if not confirmed:
                        raise ValueError("Explicit human confirmation is required.")
                    fresh = histories.get(selected, ()) if is_guest else read_history(client, user.id, task_id)
                    if fresh != history:
                        raise ValueError("Artwork changed; reload and review the current revision.")
                    updated = transition(task_id, fresh, action, expected_revision=state.revision,
                                         expected_stage=state.stage, note=note,
                                         reference=reference, confirmed=confirmed)
                    if is_guest:
                        histories[selected] = updated
                    else:
                        append_event(client, user.id, task_id, fresh, updated[-1])
                except ValueError as error:
                    st.warning(str(error))
                except Exception:
                    st.error("Artwork was not saved. Reload and review before retrying.")
                else:
                    st.session_state["notice"] = "Artwork action saved."
                    st.rerun()
