import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).with_name("app.py"))

class GuestAppTests(unittest.TestCase):
    def button(self, app, label):
        return next(b for b in app.button if b.label == label)

    def assert_no_errors(self, app):
        self.assertEqual(list(app.exception), [])

    def test_offline_demo_and_human_approval(self):
        with patch("auth.get_user", side_effect=RuntimeError("PRIVATE_TEST_SENTINEL")) as user, patch("auth.get_client", side_effect=AssertionError("Unexpected network access")) as client:
            app = AppTest.from_file(APP, default_timeout=45).run()
            self.assert_no_errors(app)
            self.assertNotIn("PRIVATE_TEST_SENTINEL", str(app))
            self.button(app, "Continue as Guest").click().run()
            self.assert_no_errors(app)
            self.assertTrue(app.session_state["guest_mode"])
            auth_calls_after_guest_entry = user.call_count
            self.button(app, "Start with fictional demo data").click().run()
            self.assert_no_errors(app)
            self.assertEqual(len(app.session_state["guest_tasks"]), 15)
            app.text_area(key="ai_description").input("Create a social media poster").run()
            self.button(app, "Analyze Work Request").click().run()
            self.assert_no_errors(app)
            self.button(app, "Approve and Create Work").click().run()
            self.assert_no_errors(app)
            self.assertEqual(len(app.session_state["guest_tasks"]), 15)
            self.assertTrue(any("Human approval is required" in w.value for w in app.warning))
            client.assert_not_called()
            self.assertEqual(user.call_count, auth_calls_after_guest_entry)

    def test_authentication_entry_available_when_configured(self):
        with patch("auth.get_user", return_value=None), patch("auth.get_client", side_effect=AssertionError("Unexpected network access")):
            app = AppTest.from_file(APP, default_timeout=45).run()
            self.assert_no_errors(app)
            self.assertTrue(any(b.label == "Continue as Guest" for b in app.button))
            self.assertTrue(any(b.label == "Create Account" for b in app.button))
