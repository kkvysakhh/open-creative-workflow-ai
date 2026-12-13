import copy
import csv
import io
import unittest
from datetime import date

from reporting_engine import build_report, executive_summary, attention_csv

TODAY = date(2026, 12, 13)


def task(i, *, status="Pending", deadline="2026-12-13", assignee="", category="Packaging Design", priority="Medium", work="Fictional task"):
    return {"ID": i, "Work": work, "Category": category, "Assigned To": assignee,
            "Deadline": deadline, "Priority": priority, "Status": status}


def report(rows, **kwargs):
    return build_report(rows, today=TODAY, **kwargs)


class ReportingTests(unittest.TestCase):
    def test_empty(self):
        r = report([])
        self.assertEqual(r["counts"]["total"], 0)
        self.assertIsNone(r["completion_rate"])
        self.assertEqual(r["attention"], [])

    def test_completed_not_overdue(self):
        r = report([task(1,status="Completed",deadline="2026-12-01",priority="High")])
        self.assertEqual(r["counts"]["overdue"], 0)
        self.assertEqual(r["counts"]["high_priority"], 0)
        self.assertEqual(r["counts"]["unassigned"], 0)
        self.assertEqual(r["completion_rate"],100.0)

    def test_overdue_open(self):
        self.assertEqual(report([task(1,deadline="2026-12-12")])["counts"]["overdue"],1)

    def test_due_today_and_soon_disjoint(self):
        r = report([task(1), task(2,deadline="2026-12-16"), task(3,deadline="2026-12-17")])
        self.assertEqual((r["counts"]["due_today"],r["counts"]["due_soon"]),(1,1))

    def test_attention_deduplication(self):
        r = report([task(1,deadline="2026-12-12",priority="High")])
        self.assertEqual(len(r["attention"]),1)
        self.assertEqual(set(r["attention"][0]["Reasons"]),{"Overdue","Unassigned","High priority"})

    def test_status_totals_and_rate(self):
        r = report([task(1,status="Completed"),task(2,status="Assigned"),task(3,status="In Progress")])
        self.assertEqual(sum(r["status_counts"].values()),3)
        self.assertEqual(r["counts"]["open"],2)
        self.assertEqual(r["completion_rate"],33.3)

    def test_range_inclusive(self):
        rows=[task(1,deadline="2026-12-12"),task(2),task(3,deadline="2026-12-14"),task(4,deadline="2026-12-15")]
        r = report(rows,start=date(2026,12,13),end=date(2026,12,14))
        self.assertEqual(r["counts"]["total"],2)

    def test_bad_range(self):
        with self.assertRaises(ValueError):
            report([], start=date(2026,12,14),end=TODAY)

    def test_undated_in_full_snapshot(self):
        r = report([task(1,deadline="invalid")])
        self.assertEqual(r["counts"]["missing_deadline"],1)
        self.assertEqual(r["counts"]["overdue"],0)

    def test_undated_excluded_reported_in_range(self):
        r = report([task(1,deadline=None)],start=TODAY,end=TODAY)
        self.assertEqual(r["counts"]["total"],0)
        self.assertEqual(r["excluded_undated"],1)

    def test_unknown_status(self):
        r=report([task(1,status="unknown")])
        self.assertEqual(r["status_counts"]["Unknown"],1)
        self.assertEqual(r["counts"]["open"],1)

    def test_unassigned_normalizes(self):
        r=report([task(1),task(2,assignee=" UNASSIGNED "),task(3,assignee="Demo A")])
        self.assertEqual(r["counts"]["unassigned"],2)
        self.assertEqual(sum(x["total"] for x in r["team"]),3)

    def test_category_and_team_reconcile(self):
        r=report([task(1,category="Photography",assignee="Demo A"),task(2,status="Completed",assignee="Demo A")])
        self.assertEqual(sum(r["category_counts"].values()),2)
        self.assertEqual(r["team"][0]["completed"],1)

    def test_attention_order(self):
        r=report([task(1),task(2,deadline="2026-12-12")])
        self.assertEqual(r["attention"][0]["ID"],"2")

    def test_csv_formula_injection(self):
        r=report([task(1,work="  =2+2",assignee="@test")])
        row=next(csv.DictReader(io.StringIO(attention_csv(r))))
        self.assertEqual(row["Work"],"'=2+2")  # normalized whitespace; formula neutralized
        self.assertEqual(row["Assigned To"],"'@test")

    def test_csv_unicode_and_quoting(self):
        r=report([task(1,work='Demo, "art" — design')])
        row=next(csv.DictReader(io.StringIO(attention_csv(r))))
        self.assertEqual(row["Work"],'Demo, "art" — design')

    def test_summary_is_snapshot(self):
        summary=executive_summary(report([task(1)]))
        self.assertIn("Snapshot of current statuses",summary)
        self.assertIn("Total: 1",summary)

    def test_no_mutation(self):
        rows=[task(1)]
        original=copy.deepcopy(rows)
        report(rows)
        self.assertEqual(rows,original)


if __name__ == "__main__":
    unittest.main()
