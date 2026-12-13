import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from artwork_engine import ArtworkEvent, current_state, transition

TASK = "demo-task-1"
NOW = datetime(2026, 12, 13, 6, 30, tzinfo=timezone.utc)


def step(history, action, **kwargs):
    state = current_state(TASK, history)
    args = dict(expected_revision=state.revision, expected_stage=state.stage, now=NOW)
    args.update(kwargs)
    return transition(TASK, history, action, **args)


def draft():
    return step((), "create_revision")


def submitted():
    return step(draft(), "submit_proof", reference="Demo_Gift_Box_R1.pdf", confirmed=True)


def approved():
    return step(submitted(), "approve_proof", confirmed=True)


class ArtworkTests(unittest.TestCase):
    def test_initial_state(self):
        self.assertEqual(current_state(TASK, ()).stage, "Not started")

    def test_create_revision_one(self):
        state = current_state(TASK, draft())
        self.assertEqual((state.revision, state.stage), (1, "Draft"))

    def test_no_proof_before_revision(self):
        with self.assertRaises(ValueError):
            step((), "submit_proof", reference="test.pdf", confirmed=True)

    def test_proof_requires_reference(self):
        with self.assertRaises(ValueError):
            step(draft(), "submit_proof", confirmed=True)

    def test_submit_confirmation(self):
        with self.assertRaises(ValueError):
            step(draft(), "submit_proof", reference="test.pdf")

    def test_proof_submission(self):
        state = current_state(TASK, submitted())
        self.assertEqual(state.stage, "Under review")
        self.assertEqual(state.proof_reference, "Demo_Gift_Box_R1.pdf")

    def test_approval_without_confirmation_blocked(self):
        with self.assertRaises(ValueError):
            step(submitted(), "approve_proof")

    def test_approval_before_submission_blocked(self):
        with self.assertRaises(ValueError):
            step(draft(), "approve_proof", confirmed=True)

    def test_approval_success(self):
        self.assertEqual(current_state(TASK, approved()).stage, "Approved")

    def test_changes_require_feedback(self):
        with self.assertRaises(ValueError):
            step(submitted(), "request_changes", confirmed=True)

    def test_changes_require_confirmation(self):
        with self.assertRaises(ValueError):
            step(submitted(), "request_changes", note="Improve contrast")

    def test_revision_loop_retains_history(self):
        h = step(submitted(), "request_changes", note="Improve contrast", confirmed=True)
        h2 = step(h, "create_revision", note="Contrast updated")
        s = current_state(TASK, h2)
        self.assertEqual((s.revision, s.stage), (2, "Draft"))
        self.assertEqual(h2[:-1], h)
        self.assertEqual(h2[-2].note, "Improve contrast")
        self.assertEqual(s.proof_reference, "")

    def test_stale_revision_blocked(self):
        h = step(submitted(), "request_changes", note="Change text", confirmed=True)
        h = step(h, "create_revision")
        with self.assertRaises(ValueError):
            step(h, "submit_proof", expected_revision=1, reference="old.pdf", confirmed=True)

    def test_stale_stage_blocked(self):
        with self.assertRaises(ValueError):
            step(submitted(), "approve_proof", expected_stage="Draft", confirmed=True)

    def test_no_duplicate_proof(self):
        with self.assertRaises(ValueError):
            step(submitted(), "submit_proof", reference="other.pdf", confirmed=True)

    def test_no_new_revision_without_changes(self):
        with self.assertRaises(ValueError):
            step(submitted(), "create_revision")

    def test_no_delivery_before_approval(self):
        with self.assertRaises(ValueError):
            step(submitted(), "record_delivery", reference="final.pdf", confirmed=True)

    def test_delivery_requires_reference(self):
        with self.assertRaises(ValueError):
            step(approved(), "record_delivery", confirmed=True)

    def test_delivery_confirmation(self):
        with self.assertRaises(ValueError):
            step(approved(), "record_delivery", reference="final.pdf")

    def test_delivery_success_and_terminal(self):
        h = step(approved(), "record_delivery", reference="Demo_Final.pdf", confirmed=True)
        state = current_state(TASK, h)
        self.assertEqual(state.stage, "Delivered")
        self.assertEqual(state.delivery_reference, "Demo_Final.pdf")
        with self.assertRaises(ValueError):
            step(h, "create_revision")

    def test_cross_task_history_rejected(self):
        with self.assertRaises(ValueError):
            current_state("another-task", draft())

    def test_invalid_event_history_rejected(self):
        h = (replace(draft()[0], revision=2),)
        with self.assertRaises(ValueError):
            current_state(TASK, h)

    def test_unconfirmed_approval_history_rejected(self):
        h = approved()
        with self.assertRaises(ValueError):
            current_state(TASK, h[:-1] + (replace(h[-1], confirmed=False),))

    def test_timestamp_must_be_aware(self):
        with self.assertRaises(ValueError):
            step((), "create_revision", now=NOW.replace(tzinfo=None))

    def test_backdated_event_rejected(self):
        with self.assertRaises(ValueError):
            step(draft(), "submit_proof", reference="test.pdf", confirmed=True, now=NOW-timedelta(seconds=1))

    def test_input_limits(self):
        with self.assertRaises(ValueError):
            step(draft(), "submit_proof", reference="x"*501, confirmed=True)

    def test_input_immutable(self):
        h = submitted()
        new = step(h, "approve_proof", confirmed=True)
        self.assertEqual(len(h), 2)
        self.assertEqual(new[:-1], h)
        self.assertEqual(len(new), 3)


if __name__ == "__main__":
    unittest.main()
