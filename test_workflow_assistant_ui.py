"""Regression and scope tests for the v0.9 read-only Streamlit adapter."""
import copy
import unittest
from datetime import date
from types import SimpleNamespace
from assignment_engine import Profile
from artwork_engine import transition
from test_deadline_ui import Query, events
from workflow_assistant_ui import MODES, workspace_widget_prefix, show_workflow_assistant

TODAY = date(2026, 12, 13)
TASK = {"ID": "1", "Work": "Fictional shipping box", "Category": "Packaging Design",
        "Deadline": "2026-12-14", "Priority": "Medium", "Status": "Pending", "Assigned To": ""}
PROFILES = (Profile("Demo Designer", ("Packaging Design",), 3),)


class MockUI:
    def __init__(self, mode, values=None):
        self.mode = mode
        self.values = values or {}
        self.session_state = {}
        self.metrics = {}
        self.tables = []
        self.messages = []
        self.warnings = []
        self.keys = []
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def expander(self, *args, **kwargs): return self
    def columns(self, n): return [self]*n
    def _key(self, kwargs): self.keys.append(kwargs["key"])
    def selectbox(self, label, options, **kwargs):
        self._key(kwargs)
        return self.values.get(label, self.mode if label == "What would you like help with?" else options[kwargs.get("index", 0)])
    def text_area(self, label, **kwargs):
        self._key(kwargs)
        return self.values.get(label, "")
    def date_input(self, label, **kwargs):
        self._key(kwargs)
        return TODAY
    def number_input(self, label, **kwargs):
        self._key(kwargs)
        return self.values.get(label, kwargs["value"])
    def checkbox(self, label, **kwargs):
        self._key(kwargs)
        return self.values.get(label, kwargs["value"])
    def caption(self, text): self.messages.append(text)
    def text(self, text): self.messages.append(text)
    def write(self, *args): self.messages.append(" ".join(map(str,args)))
    def subheader(self, text): self.messages.append(text)
    def metric(self, key, value): self.metrics[key] = value
    def dataframe(self, data, **kwargs): self.tables.append(data)
    def warning(self, text): self.warnings.append(text)
    def info(self, text): self.messages.append(text)


def no_db():
    raise AssertionError("Unexpected database access")


class AssistantUITests(unittest.TestCase):
    def run_ui(self, mode, *, records=None, values=None, is_guest=True, user=None, get_client=no_db, profiles=PROFILES):
        ui = MockUI(mode, values)
        show_workflow_assistant(ui, [TASK] if records is None else records, is_guest, user, get_client, profiles)
        return ui

    def test_summary_guest_no_db(self):
        ui = self.run_ui(MODES[0])
        self.assertEqual(ui.metrics["Assistant total"], 1)
        self.assertEqual(ui.metrics["Assistant open"], 1)

    def test_private_summary_no_extra_query(self):
        ui = self.run_ui(MODES[0], is_guest=False, user=SimpleNamespace(id="owner-a"))
        self.assertEqual(ui.metrics["Assistant total"], 1)

    def test_guest_attention_does_not_read_db(self):
        ui = self.run_ui(MODES[1])
        self.assertTrue(ui.tables)
        self.assertFalse(ui.warnings)

    def test_private_artwork_uses_owner_and_task_filter(self):
        q = Query(events())
        ui = self.run_ui(MODES[1], is_guest=False, user=SimpleNamespace(id="owner-a"), get_client=lambda:q)
        self.assertIn(("eq","user_id","owner-a"),q.calls)
        self.assertIn(("in","task_id",["1"]),q.calls)
        self.assertIn("Proof awaiting review",ui.tables[0][0]["Reasons"])

    def test_reject_cross_owner_with_fallback(self):
        q = Query(events(owner="owner-b"))
        ui = self.run_ui(MODES[1], is_guest=False, user=SimpleNamespace(id="owner-a"), get_client=lambda:q)
        self.assertTrue(ui.warnings)
        self.assertNotIn("Proof awaiting review",str(ui.tables))

    def test_guest_history_not_in_scope_excluded(self):
        ui = MockUI(MODES[1])
        ui.session_state["guest_artwork"] = {"other": transition("other",(),"create_revision",expected_revision=0,expected_stage="Not started",confirmed=True)}
        show_workflow_assistant(ui,[TASK],True,None,no_db,PROFILES)
        self.assertNotIn("other",str(ui.tables))

    def test_db_fallback_is_generic(self):
        def failed(): raise RuntimeError("private token example")
        ui = self.run_ui(MODES[1], is_guest=False, user=SimpleNamespace(id="owner-a"),get_client=failed)
        self.assertTrue(ui.warnings)
        self.assertNotIn("private token example",str(ui.warnings))

    def test_workload_mode_never_fetches_artwork(self):
        ui = self.run_ui(MODES[2], records=[{**TASK,"Assigned To":"Demo Designer"}],
                         values={"Assistant workload threshold":1},is_guest=False,user=SimpleNamespace(id="owner-a"))
        self.assertEqual(ui.tables[0][0]["Due or overdue"],1)

    def test_plan_does_not_create(self):
        tasks=[copy.deepcopy(TASK)]
        ui=self.run_ui(MODES[3], records=tasks, values={"Assistant work description":"gift box packaging"})
        self.assertEqual(ui.tables[0][0]["Assigned To"],"")
        self.assertEqual(ui.tables[0][0]["Status"],"Pending")
        self.assertEqual(tasks,[TASK])
        self.assertTrue(any("explicitly approve" in m for m in ui.messages))

    def test_blank_plan_no_draft(self):
        ui=self.run_ui(MODES[3])
        self.assertFalse(ui.tables)

    def test_pending_review_no_assignment(self):
        tasks=[copy.deepcopy(TASK)]
        ui=self.run_ui(MODES[4],records=tasks,values={"Assistant unassigned work":"1"})
        self.assertEqual(tasks,[TASK])
        self.assertTrue(any("Nothing was assigned" in m for m in ui.messages))

    def test_outside_scope_review_rejected(self):
        ui=self.run_ui(MODES[4],values={"Assistant unassigned work":"foreign"})
        self.assertTrue(ui.warnings)
        self.assertFalse(ui.tables)

    def test_missing_auth_does_not_render_tasks(self):
        ui=self.run_ui(MODES[0],is_guest=False,user=None)
        self.assertFalse(ui.metrics)
        self.assertTrue(ui.warnings)

    def test_widget_keys_distinct_across_owners_guest_epochs(self):
        a=workspace_widget_prefix(False,SimpleNamespace(id="owner-a"),{})
        b=workspace_widget_prefix(False,SimpleNamespace(id="owner-b"),{})
        g0=workspace_widget_prefix(True,None,{"artwork_epoch":0})
        g1=workspace_widget_prefix(True,None,{"artwork_epoch":1})
        self.assertEqual(len({a,b,g0,g1}),4)
        self.assertNotIn("owner-a",a)

    def test_inconsistent_guest_auth_rejected(self):
        ui=self.run_ui(MODES[0],is_guest=True,user=SimpleNamespace(id="owner-a"))
        self.assertFalse(ui.metrics)
        self.assertTrue(ui.warnings)

if __name__=="__main__": unittest.main()
