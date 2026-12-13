"""Mocked storage contract and interface checks (no credentials or network)."""
import unittest
from types import SimpleNamespace
from artwork_ui import read_history, append_event, show_artwork
from artwork_engine import transition

class Query:
    def __init__(self, rows=()):
        self.rows = list(rows)
        self.filters = []
        self.payload = None
    def table(self, name):
        assert name == "artwork_events"
        return self
    def select(self, *args): return self
    def eq(self, key, value):
        self.filters.append((key, value))
        return self
    def order(self, key): return self
    def range(self, start, end):
        self.bounds = (start, end)
        return self
    def insert(self, payload):
        self.payload = payload
        return self
    def execute(self):
        start, end = getattr(self, "bounds", (0, 499))
        return SimpleNamespace(data=self.rows[start:end+1])

class FakeStreamlit:
    def __init__(self, confirm=True, action=None):
        self.session_state = {}
        self.confirm = confirm
        self.action = action
        self.warnings = []
        self.messages = []
        self.did_rerun = False
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def expander(self, *args, **kwargs): return self
    def form(self, *args, **kwargs): return self
    def caption(self, value): pass
    def write(self, value): pass
    def text(self, value): pass
    def dataframe(self, *args, **kwargs): pass
    def selectbox(self, label, choices, **kwargs):
        return self.action if label == "Artwork action" and self.action else choices[0]
    def text_input(self, *args, **kwargs): return "fictional.pdf"
    def text_area(self, *args, **kwargs): return "Fictional feedback"
    def checkbox(self, *args, **kwargs): return self.confirm
    def form_submit_button(self, *args): return True
    def warning(self, msg): self.warnings.append(msg)
    def info(self, msg): self.messages.append(msg)
    def success(self, msg): self.messages.append(msg)
    def error(self, msg): self.messages.append(msg)
    def rerun(self): self.did_rerun = True

class ArtworkIntegrationTests(unittest.TestCase):
    def test_read_scope(self):
        client = Query()
        self.assertEqual(read_history(client, "fictional-owner", 7), ())
        self.assertEqual(client.filters, [("user_id","fictional-owner"),("task_id",7)])

    def test_insert_scope_no_client_timestamp(self):
        client = Query()
        event = transition(7, (), "create_revision", expected_revision=0,
                           expected_stage="Not started", confirmed=True)[-1]
        append_event(client, "fictional-owner", 7, (), event)
        self.assertEqual(client.payload["sequence"], 1)
        self.assertEqual(client.payload["user_id"], "fictional-owner")
        self.assertNotIn("timestamp", client.payload)

    def test_guest_end_to_end(self):
        st = FakeStreamlit()
        tasks = [{"ID":7,"Work":"Fictional label"}]
        for action in ("create_revision","submit_proof","request_changes",
                       "create_revision","submit_proof","approve_proof","record_delivery"):
            st.action = action
            show_artwork(st,tasks,True,None,None)
        history = st.session_state["guest_artwork"]["7"]
        self.assertEqual(len(history),7)
        self.assertEqual(history[-1].stage,"Delivered")
        self.assertEqual(history[-1].revision,2)

    def test_no_confirmation(self):
        st = FakeStreamlit(False)
        show_artwork(st,[{"ID":7,"Work":"Fictional label"}],True,None,None)
        self.assertTrue(st.warnings)
        self.assertEqual(st.session_state["guest_artwork"],{})

    def test_missing_migration_safe(self):
        st = FakeStreamlit()
        def unavailable(): raise RuntimeError("unavailable")
        show_artwork(st,[{"ID":7,"Work":"Fictional label"}],False,
                     SimpleNamespace(id="fictional-owner"),unavailable)
        self.assertIn("migration", st.messages[-1])
        self.assertFalse(st.did_rerun)
