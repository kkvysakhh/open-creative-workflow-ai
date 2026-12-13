import unittest
from session_guard import reset_for_identity

class SessionGuardTests(unittest.TestCase):
    def test_same_owner_preserves_values(self):
        state = {"_workspace_owner": "a", "draft": "fictional"}
        self.assertFalse(reset_for_identity(state, "a"))
        self.assertEqual(state["draft"], "fictional")

    def test_signout_clears_private_values_and_client(self):
        state = {"_workspace_owner": "a", "draft": "fictional", "supabase_client": object()}
        self.assertTrue(reset_for_identity(state, None))
        self.assertEqual(state, {})

    def test_switch_keeps_only_new_identity_and_client(self):
        client = object()
        state = {"_workspace_owner": "a", "draft": "fictional", "supabase_client": client}
        self.assertTrue(reset_for_identity(state, "b"))
        self.assertEqual(state, {"_workspace_owner": "b", "supabase_client": client})

    def test_guest_stays_local(self):
        state = {"guest_tasks": ["fictional"]}
        self.assertFalse(reset_for_identity(state, None))
        self.assertEqual(state, {"guest_tasks": ["fictional"]})
