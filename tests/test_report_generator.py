"""Unit tests for report_generator aggregation logic.

Run from the project root with:
    python3 -m unittest
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from report_generator import (  # noqa: E402
    aggregate,
    build_report,
    grand_totals,
    parse_int,
    rate,
    top_performer,
)


def make_row(agent="Agent A", project="Project Alpha", **metrics):
    row = {"date": "2026-01-05", "agent": agent, "project": project}
    for column in (
        "calls_made", "calls_answered", "leads_assigned",
        "leads_contacted", "meetings_booked", "deals_closed",
    ):
        row[column] = metrics.get(column, 0)
    return row


class ParseIntTests(unittest.TestCase):
    def test_blank_and_missing_values_are_zero(self):
        self.assertEqual(parse_int(""), 0)
        self.assertEqual(parse_int(None), 0)
        self.assertEqual(parse_int("  "), 0)

    def test_numbers_with_commas_and_decimals(self):
        self.assertEqual(parse_int("1,200"), 1200)
        self.assertEqual(parse_int("7.0"), 7)

    def test_garbage_is_zero(self):
        self.assertEqual(parse_int("n/a"), 0)


class AggregationTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            make_row("Agent A", "Project Alpha", calls_made=10, leads_assigned=5,
                     leads_contacted=4, meetings_booked=2, deals_closed=1),
            make_row("Agent A", "Project Beta", calls_made=6, leads_assigned=3,
                     leads_contacted=3, meetings_booked=1, deals_closed=0),
            make_row("Agent B", "Project Alpha", calls_made=12, leads_assigned=6,
                     leads_contacted=2, meetings_booked=0, deals_closed=0),
        ]

    def test_grand_totals(self):
        totals = grand_totals(self.rows)
        self.assertEqual(totals["calls_made"], 28)
        self.assertEqual(totals["leads_assigned"], 14)
        self.assertEqual(totals["deals_closed"], 1)

    def test_aggregate_by_agent(self):
        by_agent = aggregate(self.rows, "agent")
        self.assertEqual(by_agent["Agent A"]["calls_made"], 16)
        self.assertEqual(by_agent["Agent A"]["meetings_booked"], 3)
        self.assertEqual(by_agent["Agent B"]["leads_contacted"], 2)

    def test_aggregate_by_project(self):
        by_project = aggregate(self.rows, "project")
        self.assertEqual(by_project["Project Alpha"]["leads_assigned"], 11)
        self.assertEqual(by_project["Project Beta"]["deals_closed"], 0)

    def test_top_performer_prefers_deals(self):
        by_agent = aggregate(self.rows, "agent")
        name, metrics = top_performer(by_agent)
        self.assertEqual(name, "Agent A")
        self.assertEqual(metrics["deals_closed"], 1)

    def test_top_performer_empty(self):
        self.assertIsNone(top_performer({}))


class RateTests(unittest.TestCase):
    def test_rate_percentage(self):
        self.assertAlmostEqual(rate(1, 4), 25.0)

    def test_rate_zero_denominator(self):
        self.assertEqual(rate(5, 0), 0.0)


class ReportTests(unittest.TestCase):
    def test_report_contains_sections(self):
        rows = [make_row(calls_made=10, calls_answered=5, leads_assigned=4,
                         leads_contacted=3, meetings_booked=1, deals_closed=1)]
        report = build_report(rows)
        self.assertIn("# Daily Activity Report", report)
        self.assertIn("## Top performer", report)
        self.assertIn("## By agent", report)
        self.assertIn("## By project", report)
        self.assertIn("Agent A", report)

    def test_empty_report(self):
        self.assertIn("No activity rows", build_report([]))


if __name__ == "__main__":
    unittest.main()
