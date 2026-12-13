"""Streamlit wrapper for the read-only assistant; no save or assignment callbacks."""
from datetime import date
from hashlib import sha256
from assignment_engine import CATEGORIES
from creative_classifier import suggest
from deadline_ui import guest_artwork_stages, read_artwork_stages
from workflow_assistant import answer, plan_request, review_assignment

MODES = ("Workflow summary", "What needs attention?", "Workload warnings",
         "Plan a new work request", "Review an unassigned task")


def workspace_widget_prefix(is_guest, user, state):
    """Prevent assistant widget values from following a different account or guest import."""
    if is_guest:
        if user is not None:
            raise PermissionError("Workspace mode does not match authentication.")
        identity = "guest:" + str(state.get("artwork_epoch", 0))
    else:
        owner = getattr(user, "id", None)
        if not owner:
            raise PermissionError("Sign in to use a private workspace.")
        identity = "private:" + str(owner)
    return "v09_" + sha256(identity.encode()).hexdigest()[:20] + "_"


def scoped_stages(st, tasks, is_guest, user, get_client):
    """Delegate to the v0.8 validated, owner- and task-scoped read adapter."""
    try:
        if is_guest:
            return guest_artwork_stages(tasks, st.session_state.get("guest_artwork", {}))
        return read_artwork_stages(get_client(), user.id, tasks)
    except Exception:
        st.warning("Artwork context is unavailable. Using task statuses only.")
        return {}


def show_candidates(st, review):
    st.caption(review["message"])
    if review["ranked"]:
        st.subheader("Eligible candidates — review only")
        st.dataframe([{"Candidate": r["name"], "Active tasks": r["active"],
                       "Capacity": r["capacity"], "Free slots": r["free_slots"],
                       "Due by deadline": r["due_by_deadline"],
                       "Unknown deadlines": r["unknown_deadlines"], "Reason": r["reason"]}
                      for r in review["ranked"]], hide_index=True)
    else:
        st.info("No eligible candidate found. Leave unassigned until a human reviews.")
    if review["excluded"]:
        st.subheader("Why candidates were excluded")
        st.dataframe(review["excluded"], hide_index=True)


def show_workflow_assistant(st, tasks, is_guest, user, get_client, profiles):
    """Use the existing authorized snapshot, never cache answers or write records."""
    with st.expander("AI-Powered Workflow Assistant | v0.9", expanded=True):
        st.caption("Local classification and explainable workflow analysis. Choose a supported question; this is not a general-purpose chatbot. No external AI API or automatic task changes.")
        try:
            prefix = workspace_widget_prefix(is_guest, user, st.session_state)
        except PermissionError:
            st.warning("Please sign in to use your private workspace.")
            return
        mode = st.selectbox("What would you like help with?", MODES, key=prefix+"mode")
        try:
            if mode in MODES[:3]:
                reference = st.date_input("Assistant reference date", value=date.today(), key=prefix+"date")
                if mode == MODES[0]:
                    result = answer("summarize", tasks, today=reference)
                    counts = result["counts"]
                    cols = st.columns(3)
                    cols[0].metric("Assistant total", counts["total"])
                    cols[1].metric("Assistant completed", counts["completed"])
                    cols[2].metric("Assistant open", counts["open"])
                    st.text(result["message"])
                else:
                    lookahead = st.number_input("Assistant lookahead (days)", min_value=1, max_value=30,
                                                value=3, step=1, key=prefix+"lookahead")
                    threshold = st.number_input("Assistant workload threshold", min_value=1, max_value=100,
                                                value=3, step=1, key=prefix+"threshold")
                    include = mode == MODES[1] and st.checkbox("Use artwork review context in assistant", value=True,
                                                             key=prefix+"artwork")
                    stages = scoped_stages(st, tasks, is_guest, user, get_client) if include else {}
                    result = answer("what needs attention" if mode == MODES[1] else "workload warnings",
                                    tasks, today=reference, lookahead=int(lookahead),
                                    capacity_warning=int(threshold), artwork_stages=stages)
                    st.caption(f"Current snapshot through {result['horizon_end']}; not a delivery prediction.")
                    if mode == MODES[1]:
                        cols = st.columns(3)
                        for col, severity in zip(cols, ("Critical", "High", "Watch")):
                            col.metric("Assistant "+severity, result["counts"][severity])
                        if result["alerts"]:
                            st.dataframe([{**a, "Reasons": "; ".join(a["Reasons"]),
                                           "Suggested actions": "; ".join(a["Suggested actions"])}
                                          for a in result["alerts"]], hide_index=True)
                        else:
                            st.info("No alerts in this window.")
                    elif result["workload_warnings"]:
                        st.dataframe([{**row, "Task IDs": ", ".join(row["Task IDs"])}
                                      for row in result["workload_warnings"]], hide_index=True)
                    else:
                        st.info("No assignee reaches the selected workload threshold.")
                    st.caption(result["message"])
            elif mode == MODES[3]:
                desc = st.text_area("Assistant work description", max_chars=1000, key=prefix+"description")
                if not desc.strip():
                    st.info("Describe a creative work request to see a draft.")
                    return
                classification = suggest(desc)
                st.write("Suggested category:", classification["category"])
                st.write("Suggested professional role:", classification["role"])
                st.caption("Matched terms: " + (", ".join(classification["matched_terms"]) or "None; review manually"))
                category = st.selectbox("Assistant reviewed category", ("Use classifier suggestion",)+CATEGORIES,
                                        key=prefix+"category")
                deadline = st.date_input("Assistant planned deadline", value=date.today(), key=prefix+"planned_deadline")
                priority = st.selectbox("Assistant planned priority", ("Low", "Medium", "High"), index=1, key=prefix+"priority")
                plan = plan_request(desc, deadline=deadline, priority=priority, profiles=profiles,
                                    records=tasks, today=date.today(), reviewed_category=None if category == "Use classifier suggestion" else category)
                st.subheader("Work request draft — not saved")
                st.dataframe([plan["draft"]], hide_index=True)
                show_candidates(st, plan["candidate_review"])
                st.info("To save, use AI Work Request Assistant v0.4, review the draft and explicitly approve creation. Use Intelligent Task Assignment v0.5 to review and approve an assignment. This planner never saves a record.")
            elif mode == MODES[4]:
                pending = {str(t["ID"]): t for t in tasks if t.get("Status") == "Pending"
                           and str(t.get("Assigned To") or "").strip().casefold() in ("", "unassigned")}
                if not pending:
                    st.info("No unassigned Pending task in this workspace.")
                    return
                task_id = st.selectbox("Assistant unassigned work", [None]+list(pending),
                                       format_func=lambda k: "Choose a task" if k is None else f"{pending[k]['Work']} — {k}",
                                       key=prefix+"pending")
                if task_id is not None:
                    review = review_assignment(task_id, records=tasks, profiles=profiles, today=date.today())
                    show_candidates(st, review["candidate_review"])
                    st.info("To assign, open Intelligent Task Assignment v0.5, select the task and candidate, then confirm human approval. Nothing was assigned here.")
            else:
                st.info("Select a supported assistant question.")
        except (ValueError, TypeError, KeyError, OverflowError):
            st.warning("Unable to analyze the current data or selections. Review the task fields and team profiles.")
