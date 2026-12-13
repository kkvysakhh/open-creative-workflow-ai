"""Workspace identity boundary: do not retain one user's UI values for another."""
def reset_for_identity(state, owner):
    """Clear private widget/session data when an established owner changes.

    Keep the already authenticated client only when a new verified owner exists.
    Return True if the host should rerun before rendering the workspace.
    Guest transitions initiated via the UI already clear the session.
    """
    current = str(owner) if owner else None
    previous = state.get("_workspace_owner")
    if previous is not None and previous != current:
        client = state.get("supabase_client") if current else None
        state.clear()
        if client is not None:
            state["supabase_client"] = client
        if current:
            state["_workspace_owner"] = current
        return True
    if current:
        state["_workspace_owner"] = current
    return False
