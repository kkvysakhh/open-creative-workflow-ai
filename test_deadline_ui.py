"""Read-only adapter and UI contract tests using synthetic data only."""
import unittest
from datetime import date
from types import SimpleNamespace
from artwork_engine import transition
from deadline_ui import read_artwork_stages, guest_artwork_stages, display_rows, show_deadline_alerts
from deadline_engine import build_alerts


def task(tid="1", status="In Progress"):
    return {"ID": tid, "Work": "Fictional work", "Assigned To": "Demo", "Category": "Artwork",
            "Status": status, "Deadline": "2026-12-13", "Priority": "Medium"}


def events(tid="1", owner="owner-a"):
    return [
        {"task_id": tid, "user_id": owner, "sequence": 1, "revision": 1, "action": "create_revision",
         "stage": "Draft", "created_at": "2026-12-13T08:00:00+00:00", "note": "", "reference": "", "confirmed": True},
        {"task_id": tid, "user_id": owner, "sequence": 2, "revision": 1, "action": "submit_proof",
         "stage": "Under review", "created_at": "2026-12-13T08:01:00+00:00", "note": "", "reference": "fictional.pdf", "confirmed": True},
    ]


class Query:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []
    def table(self, name):
        self.calls.append(("table", name))
        return self
    def select(self, fields):
        self.calls.append(("select", fields))
        return self
    def eq(self, k, v):
        self.calls.append(("eq", k, v))
        return self
    def in_(self, k, v):
        self.calls.append(("in", k, v))
        return self
    def order(self, name):
        self.calls.append(("order", name))
        return self
    def range(self, start, end):
        self.calls.append(("range", start, end))
        self.bounds = (start, end)
        return self
    def execute(self):
        start, end = self.bounds
        return SimpleNamespace(data=self.rows[start:end+1])


class MockUI:
    def __init__(self):
        self.session_state = {}
        self.warnings = []
        self.tables = []
        self.metrics = {}
        self.messages = []
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def expander(self, *args, **kwargs): return self
    def columns(self, n): return [self]*n
    def date_input(self, *args, **kwargs): return date(2026,12,13)
    def number_input(self, *args, **kwargs): return kwargs["value"]
    def checkbox(self, *args, **kwargs): return kwargs["value"]
    def selectbox(self, *args, **kwargs): return "All"
    def caption(self, text): pass
    def subheader(self, text): pass
    def metric(self, key, value): self.metrics[key] = value
    def dataframe(self, rows, **kwargs): self.tables.append(rows)
    def warning(self, text): self.warnings.append(text)
    def info(self, text): self.messages.append(text)
    def error(self, text): self.messages.append(text)


class DeadlineIntegrationTests(unittest.TestCase):
    def test_account_and_task_scope(self):
        q = Query(events())
        self.assertEqual(read_artwork_stages(q,"owner-a",[task(),task("closed","Completed")]),{"1":"Under review"})
        self.assertIn(("eq","user_id","owner-a"),q.calls)
        self.assertIn(("in","task_id",["1"]),q.calls)
        self.assertIn(("order","sequence"),q.calls)

    def test_cross_owner_denied(self):
        with self.assertRaises(PermissionError):
            read_artwork_stages(Query(events(owner="owner-b")),"owner-a",[task()])

    def test_cross_task_denied(self):
        with self.assertRaises(PermissionError):
            read_artwork_stages(Query(events("2")),"owner-a",[task()])

    def test_missing_owner_denied(self):
        with self.assertRaises(PermissionError):
            read_artwork_stages(Query([]),None,[task()])

    def test_invalid_sequence_rejected(self):
        r = events()
        r[1]["sequence"] = 3
        with self.assertRaises(ValueError):
            read_artwork_stages(Query(r),"owner-a",[task()])

    def test_invalid_transition_rejected(self):
        r = events()
        r[1]["stage"] = "Approved"
        with self.assertRaises(ValueError):
            read_artwork_stages(Query(r),"owner-a",[task()])

    def test_empty_tasks_no_query(self):
        q = Query([])
        self.assertEqual(read_artwork_stages(q,"owner-a",[]),{})
        self.assertEqual(q.calls,[])

    def test_guest_ignores_stale_history(self):
        h = transition("other",(),"create_revision",expected_revision=0,expected_stage="Not started",confirmed=True)
        self.assertEqual(guest_artwork_stages([task()],{"other":h}),{})

    def test_filter_keeps_source_immutable(self):
        r=build_alerts([task()],today=date(2026,12,13))
        self.assertEqual(len(display_rows(r,"High")),1)
        self.assertEqual(display_rows(r,"Critical"),[])
        self.assertIsInstance(r["alerts"][0]["Reasons"],tuple)

    def test_guest_ui_does_not_read_database(self):
        ui=MockUI()
        def forbidden(): raise AssertionError("guest database call")
        show_deadline_alerts(ui,[task()],True,None,forbidden)
        self.assertFalse(ui.warnings)
        self.assertEqual(ui.metrics["High alerts"],1)

    def test_private_ui_includes_artwork_review(self):
        ui=MockUI()
        show_deadline_alerts(ui,[task()],False,SimpleNamespace(id="owner-a"),lambda:Query(events()))
        self.assertIn("Proof awaiting review",ui.tables[0][0]["Reasons"])
        self.assertEqual(ui.metrics["High alerts"],1)

    def test_db_failure_falls_back_without_secrets(self):
        ui=MockUI()
        def failure(): raise RuntimeError("fictional secret")
        show_deadline_alerts(ui,[task()],False,SimpleNamespace(id="owner-a"),failure)
        self.assertTrue(ui.warnings)
        self.assertNotIn("fictional secret",str(ui.warnings))
        self.assertEqual(ui.metrics["High alerts"],1)

    def test_batch_pagination(self):
        from unittest.mock import patch
        q=Query(events())
        with patch("deadline_ui.PAGE_SIZE",1):
            self.assertEqual(read_artwork_stages(q,"owner-a",[task()]),{"1":"Under review"})
        self.assertIn(("range",2,2),q.calls)
