import copy
import csv
import unittest
from datetime import date
from pathlib import Path
from assignment_engine import Profile
from workflow_assistant import answer, plan_request, review_assignment

TODAY = date(2026, 12, 13)
DEADLINE = date(2026, 12, 20)
PROFILES = [Profile("Demo A", ("Packaging Design",), 3),
            Profile("Demo B", ("Social Media Design",), 2)]
TASK = {"ID": "local", "Work": "Gift box", "Category": "Packaging Design",
        "Deadline": "2026-12-14", "Assigned To": "", "Status": "Pending",
        "Priority": "Medium"}


class AssistantTests(unittest.TestCase):
    def test_summary_matches_demo(self):
        with (Path(__file__).parent / "data/sample_tasks.csv").open() as f:
            records = list(csv.DictReader(f))
        result = answer("Summarize my workflow", records, today=TODAY)
        self.assertEqual((result["counts"]["total"], result["counts"]["completed"],
                          result["counts"]["open"], result["completion_rate"]), (15, 5, 10, 33.3))

    def test_alerts_match_demo(self):
        with (Path(__file__).parent / "data/sample_tasks.csv").open() as f:
            records = list(csv.DictReader(f))
        result = answer("what needs attention?", records, today=TODAY)
        self.assertEqual(result["counts"], {"Critical": 2, "High": 2, "Watch": 0})

    def test_empty_workspace(self):
        self.assertEqual(answer("summarize", [], today=TODAY)["counts"]["total"], 0)

    def test_unsupported_does_not_guess(self):
        result = answer("delete all tasks", [TASK], today=TODAY)
        self.assertEqual(result["intent"], "unsupported")
        self.assertNotIn("alerts", result)

    def test_question_normalization(self):
        self.assertEqual(answer("  WHAT needs attention?! ", [TASK], today=TODAY)["intent"], "attention")

    def test_artwork_context(self):
        result = answer("deadline alerts", [TASK], today=TODAY,
                        artwork_stages={"local": "Under review", "other": "Changes requested"})
        self.assertIn("Proof awaiting review", result["alerts"][0]["Reasons"])
        self.assertNotIn("other", str(result))
        self.assertNotIn("Artwork changes requested", result["alerts"][0]["Reasons"])

    def test_workload_scope(self):
        records = [{**TASK, "ID": str(i), "Assigned To": "Demo A"} for i in range(3)]
        result = answer("who is overloaded", records, today=TODAY)
        self.assertEqual(result["workload_warnings"][0]["Due or overdue"], 3)
        self.assertNotIn("alerts", result)

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            answer("summarize", [TASK, TASK], today=TODAY)

    def test_invalid_id_rejected(self):
        with self.assertRaises(ValueError):
            answer("deadline alerts", [{**TASK, "ID": ""}], today=TODAY)

    def test_input_unmodified(self):
        tasks = [copy.deepcopy(TASK)]
        before = copy.deepcopy(tasks)
        answer("deadline alerts", tasks, today=TODAY)
        plan_request("gift box packaging", deadline=DEADLINE, priority="Medium",
                     profiles=PROFILES, records=tasks, today=TODAY)
        review_assignment("local", records=tasks, profiles=PROFILES, today=TODAY)
        self.assertEqual(tasks, before)

    def test_draft_classification_and_candidate(self):
        result = plan_request("gift box packaging", deadline=DEADLINE, priority="High",
                              profiles=PROFILES, records=[], today=TODAY)
        self.assertEqual(result["draft"]["Category"], "Packaging Design")
        self.assertEqual(result["draft"]["Priority"], "High")
        self.assertEqual(result["draft"]["Assigned To"], "")
        self.assertNotIn("ID", result["draft"])
        self.assertEqual(result["candidate_review"]["ranked"][0]["name"], "Demo A")
        self.assertTrue(result["requires_human_approval"])

    def test_human_category_override(self):
        result = plan_request("gift box packaging", deadline=DEADLINE, priority="Medium",
                              profiles=PROFILES, records=[], today=TODAY,
                              reviewed_category="Social Media Design")
        self.assertEqual(result["classification"]["category"], "Packaging Design")
        self.assertEqual(result["draft"]["Category"], "Social Media Design")
        self.assertEqual(result["candidate_review"]["ranked"][0]["name"], "Demo B")

    def test_uncertain_category_no_rank(self):
        result = plan_request("xyzzy", deadline=DEADLINE, priority="Medium",
                              profiles=PROFILES, records=[], today=TODAY)
        self.assertEqual(result["draft"]["Category"], "Other")
        self.assertEqual(result["candidate_review"]["ranked"], [])

    def test_capacity_exclusion(self):
        tasks = [{**TASK, "ID": str(i), "Assigned To": "Demo A"} for i in range(3)]
        result = plan_request("gift box packaging", deadline=DEADLINE, priority="Medium",
                              profiles=PROFILES, records=tasks, today=TODAY)
        self.assertEqual(result["candidate_review"]["ranked"], [])

    def test_past_deadline_no_ranking(self):
        result = plan_request("gift box packaging", deadline=date(2026, 12, 1),
                              priority="Medium", profiles=PROFILES, records=[], today=TODAY)
        self.assertEqual(result["candidate_review"]["ranked"], [])

    def test_invalid_priority(self):
        with self.assertRaises(ValueError):
            plan_request("gift box", deadline=DEADLINE, priority="auto",
                         profiles=PROFILES, records=[], today=TODAY)

    def test_unknown_task_blocks(self):
        with self.assertRaises(ValueError):
            review_assignment("outside-workspace", records=[TASK], profiles=PROFILES, today=TODAY)

    def test_already_assigned_blocks(self):
        with self.assertRaises(ValueError):
            review_assignment("local", records=[{**TASK, "Assigned To": "Demo B"}],
                              profiles=PROFILES, today=TODAY)

    def test_completed_task_blocks(self):
        with self.assertRaises(ValueError):
            review_assignment("local", records=[{**TASK, "Status": "Completed"}],
                              profiles=PROFILES, today=TODAY)

    def test_valid_review_requires_approval(self):
        result = review_assignment("local", records=[TASK], profiles=PROFILES, today=TODAY)
        self.assertTrue(result["requires_human_approval"])
        self.assertEqual(result["candidate_review"]["ranked"][0]["name"], "Demo A")

    def test_bad_deadline_blocks(self):
        with self.assertRaises(ValueError):
            review_assignment("local", records=[{**TASK, "Deadline": "not a date"}],
                              profiles=PROFILES, today=TODAY)


if __name__ == "__main__":
    unittest.main()
