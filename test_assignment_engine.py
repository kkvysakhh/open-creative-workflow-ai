import copy
import unittest
from datetime import date, timedelta

from assignment_engine import DEMO_PROFILES, Profile, recommend

TODAY = date(2026, 12, 13)
LATER = TODAY + timedelta(days=5)
A, B = DEMO_PROFILES[:2]


def task(name, status="In Progress", deadline=LATER):
    return {"Assigned To": name, "Status": status, "Deadline": str(deadline)}


def run(tasks=(), *, category="Packaging Design", deadline=LATER,
        priority="Medium", profiles=(A, B)):
    return recommend(category, deadline, priority, profiles, tasks, today=TODAY)


class AssignmentTests(unittest.TestCase):
    def test_skill_match(self):
        result = run(profiles=DEMO_PROFILES)
        self.assertEqual({r["name"] for r in result["ranked"]}, {A.name, B.name})

    def test_lower_workload_first(self):
        self.assertEqual(run([task(A.name)])["ranked"][0]["name"], B.name)

    def test_full_capacity(self):
        result = run([task(A.name)] * A.capacity)
        self.assertEqual([r["name"] for r in result["ranked"]], [B.name])
        self.assertIn({"name": A.name, "reason": "At capacity"}, result["excluded"])

    def test_completed_excluded(self):
        result = run([task(A.name, "Completed")] * 5)
        self.assertEqual(result["ranked"][0]["active"], 0)

    def test_urgent_deadline(self):
        result = run([task(A.name, deadline=TODAY)], priority="High")
        self.assertEqual([r["name"] for r in result["ranked"]], [B.name])

    def test_due_soon(self):
        self.assertEqual(run([task(A.name, deadline=TODAY)], deadline=TODAY)["ranked"][0]["name"], B.name)

    def test_unknown_deadline_conservative(self):
        result = run([task(A.name, deadline="invalid")], priority="High")
        self.assertEqual([r["name"] for r in result["ranked"]], [B.name])

    def test_unknown_category(self):
        self.assertFalse(run(category="Other")["ranked"])

    def test_past_deadline(self):
        self.assertFalse(run(deadline=TODAY-timedelta(days=1))["ranked"])

    def test_unavailable(self):
        unavailable = Profile(A.name, A.skills, A.capacity, False)
        self.assertFalse(run(profiles=(unavailable,))["ranked"])

    def test_no_eligible(self):
        self.assertFalse(run(profiles=())["ranked"])

    def test_profile_name_normalization(self):
        self.assertEqual(run([task(" DEMO DESIGNER A ")])["ranked"][0]["name"], B.name)

    def test_duplicate_names_rejected(self):
        with self.assertRaises(ValueError):
            run(profiles=(A, A))

    def test_bad_capacity_rejected(self):
        with self.assertRaises(ValueError):
            run(profiles=(Profile("Demo", A.skills, 0),))

    def test_never_mutates_input(self):
        tasks = [task(A.name)]
        before = copy.deepcopy(tasks)
        run(tasks)
        self.assertEqual(tasks, before)

    def test_all_active_statuses_count(self):
        tasks = [task(A.name, s) for s in ("Pending", "Assigned", "In Progress", "Proof Sent")]
        self.assertEqual([r["name"] for r in run(tasks)["ranked"]], [B.name])


if __name__ == "__main__":
    unittest.main()
