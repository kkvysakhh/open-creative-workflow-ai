import copy
import unittest
from datetime import date, datetime, timedelta
from deadline_engine import build_alerts

TODAY = date(2026, 12, 13)


def task(task_id="1", days=0, status="In Progress", owner="Demo Designer",
         priority="Medium", deadline=None):
    return {"ID": task_id, "Work": "Fictional creative work", "Category": "Artwork",
            "Assigned To": owner, "Status": status, "Priority": priority,
            "Deadline": deadline if deadline is not None else (TODAY+timedelta(days=days)).isoformat()}


def report(records, **kwargs):
    return build_alerts(records, today=TODAY, **kwargs)


class DeadlineTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(report([])["counts"], {"Critical": 0, "High": 0, "Watch": 0})

    def test_overdue_high_priority_is_critical(self):
        self.assertEqual(report([task(days=-2, priority="High")])["alerts"][0]["Severity"], "Critical")

    def test_overdue_regular_is_high(self):
        self.assertEqual(report([task(days=-1)])["alerts"][0]["Severity"], "High")

    def test_unassigned_overdue_is_critical(self):
        self.assertEqual(report([task(days=-1, owner="")])["alerts"][0]["Severity"], "Critical")

    def test_due_today_is_high(self):
        self.assertEqual(report([task()])["alerts"][0]["Severity"], "High")

    def test_unassigned_today_is_critical(self):
        self.assertEqual(report([task(owner=" Unassigned ")])["alerts"][0]["Severity"], "Critical")

    def test_due_today_high_priority_is_critical(self):
        self.assertEqual(report([task(priority="High")])["alerts"][0]["Severity"], "Critical")

    def test_due_soon_regular_watch(self):
        self.assertEqual(report([task(days=1)])["alerts"][0]["Severity"], "Watch")

    def test_upcoming_high_priority_high(self):
        self.assertEqual(report([task(days=2, priority="High")])["alerts"][0]["Severity"], "High")

    def test_upcoming_unassigned_high(self):
        self.assertEqual(report([task(days=2, owner="")])["alerts"][0]["Severity"], "High")

    def test_inclusive_horizon(self):
        result = report([task("a", days=3), task("b", days=4)])
        self.assertEqual([x["ID"] for x in result["alerts"]], ["a"])

    def test_custom_horizon(self):
        self.assertEqual(len(report([task(days=7)], lookahead=7)["alerts"]), 1)

    def test_far_future_not_alerted(self):
        self.assertFalse(report([task(days=31, priority="High", owner="")])["alerts"])

    def test_completed_not_alerted(self):
        self.assertFalse(report([task(days=-5, status="Completed", owner="")])["alerts"])

    def test_bad_deadline(self):
        a = report([task(deadline="not a date")])["alerts"][0]
        self.assertIsNone(a["Days to deadline"])
        self.assertIn("Missing or invalid deadline", a["Reasons"])

    def test_missing_deadline(self):
        a = report([task(deadline="")])["alerts"][0]
        self.assertEqual(a["Severity"], "High")

    def test_noncanonical_date(self):
        self.assertIsNone(report([task(deadline="20261213")])["alerts"][0]["Days to deadline"])

    def test_date_object(self):
        self.assertEqual(report([task(deadline=TODAY)])["alerts"][0]["Days to deadline"], 0)

    def test_unknown_status_not_in_pressure(self):
        r = report([task(status="Unexpected")], capacity_warning=1)
        self.assertEqual(r["alerts"][0]["Reasons"], ("Unknown task status",))
        self.assertFalse(r["workload_warnings"])

    def test_unknown_priority_visible(self):
        self.assertIn("Unknown priority", report([task(priority="", days=40)])["alerts"][0]["Reasons"])

    def test_proof_status_alert(self):
        a = report([task(status="Proof Sent", days=2)])["alerts"][0]
        self.assertIn("Proof awaiting review", a["Reasons"])

    def test_artwork_review_alert(self):
        a = report([task(days=2)], artwork_stages={"1": "Under review"})["alerts"][0]
        self.assertEqual(a["Severity"], "High")
        self.assertIn("Proof awaiting review", a["Reasons"])

    def test_changes_requested_alert(self):
        a = report([task(days=1)], artwork_stages={"1": "Changes requested"})["alerts"][0]
        self.assertIn("Artwork changes requested", a["Reasons"])

    def test_approved_artwork_no_stale_proof_alert(self):
        a = report([task(status="Proof Sent", days=2)], artwork_stages={"1": "Approved"})["alerts"][0]
        self.assertNotIn("Proof awaiting review", a["Reasons"])

    def test_multiple_reasons_one_row(self):
        r = report([task(days=-1, owner="", priority="High")], artwork_stages={"1": "Under review"})
        self.assertEqual(len(r["alerts"]),1)
        self.assertEqual(len(r["alerts"][0]["Reasons"]),4)
        self.assertEqual(sum(r["counts"].values()), 1)

    def test_pressure_counts_only_known_open_assigned(self):
        r = report([task("a",days=-1),task("b",days=3),task("c",days=4),
                    task("d",status="Completed"),task("e",owner=""),
                    task("f",status="Unknown")], capacity_warning=2)
        self.assertEqual(r["workload_warnings"][0]["Task IDs"], ("a","b"))

    def test_pressure_threshold(self):
        self.assertFalse(report([task()], capacity_warning=2)["workload_warnings"])

    def test_sort_severity_deadline_id(self):
        r = report([task("z",days=2),task("b",days=-2),task("a",days=-2),
                    task("c",days=0,owner="")])
        self.assertEqual([a["ID"] for a in r["alerts"]], ["c","a","b","z"])

    def test_no_mutation(self):
        source = [task()]
        copy_before = copy.deepcopy(source)
        stages = {"1":"Under review"}
        report(source, artwork_stages=stages)
        self.assertEqual(source,copy_before)
        self.assertEqual(stages,{"1":"Under review"})

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            report([task(),task()])

    def test_missing_id_rejected(self):
        with self.assertRaises(ValueError):
            report([task(task_id="")])

    def test_bad_configuration(self):
        for value in (0,31,True,1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                report([],lookahead=value)
        with self.assertRaises(ValueError):
            report([],capacity_warning=0)
        with self.assertRaises(ValueError):
            build_alerts([],today=datetime(2026,12,13))

    def test_no_cross_task_stage_mix(self):
        a = report([task("a",days=1)], artwork_stages={"b":"Under review"})["alerts"][0]
        self.assertNotIn("Proof awaiting review",a["Reasons"])


if __name__ == "__main__":
    unittest.main()
