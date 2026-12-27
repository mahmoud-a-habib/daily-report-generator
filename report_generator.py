#!/usr/bin/env python3
"""Daily Report Generator.

Reads a CSV export of daily sales activity and produces a clean Markdown
summary report: overall totals, a per-agent table, a per-project table,
contact and meeting conversion rates, and the top performer of the day.

This is a demo version of a real-world automation: a daily activity report
that used to be assembled by hand (taking most of a workday) now runs in
seconds from a single CSV export. All bundled sample data is fictional.

Usage:
    python3 report_generator.py sample_data/daily_activity.csv
    python3 report_generator.py sample_data/daily_activity.csv -o output/report.md

Python 3 standard library only — no dependencies to install.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

# Numeric activity columns expected in the input CSV.
METRIC_COLUMNS = (
    "calls_made",
    "calls_answered",
    "leads_assigned",
    "leads_contacted",
    "meetings_booked",
    "deals_closed",
)


def parse_int(value: str | None) -> int:
    """Convert a CSV cell to an int, treating blanks/garbage as 0."""
    if value is None:
        return 0
    value = value.strip().replace(",", "")
    if not value:
        return 0
    try:
        return int(float(value))
    except ValueError:
        return 0


def load_rows(csv_path: Path) -> list[dict]:
    """Load activity rows from a CSV file into a list of dicts.

    Each row keeps ``date``, ``agent`` and ``project`` as strings and every
    metric column as an int. Rows without an agent name are skipped.
    """
    rows: list[dict] = []
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{csv_path} is empty or has no header row.")
        for raw in reader:
            agent = (raw.get("agent") or "").strip()
            if not agent:
                continue
            row = {
                "date": (raw.get("date") or "").strip(),
                "agent": agent,
                "project": (raw.get("project") or "Unassigned").strip() or "Unassigned",
            }
            for column in METRIC_COLUMNS:
                row[column] = parse_int(raw.get(column))
            rows.append(row)
    return rows


def empty_totals() -> dict[str, int]:
    """Return a zeroed totals dict for every metric column."""
    return {column: 0 for column in METRIC_COLUMNS}


def aggregate(rows: list[dict], key: str) -> dict[str, dict[str, int]]:
    """Sum every metric column grouped by ``key`` (e.g. agent or project)."""
    grouped: dict[str, dict[str, int]] = defaultdict(empty_totals)
    for row in rows:
        bucket = grouped[row[key]]
        for column in METRIC_COLUMNS:
            bucket[column] += row[column]
    return dict(grouped)


def grand_totals(rows: list[dict]) -> dict[str, int]:
    """Sum every metric column across all rows."""
    totals = empty_totals()
    for row in rows:
        for column in METRIC_COLUMNS:
            totals[column] += row[column]
    return totals


def rate(numerator: int, denominator: int) -> float:
    """Return numerator/denominator as a percentage, 0.0 when undefined."""
    if denominator <= 0:
        return 0.0
    return numerator / denominator * 100


def top_performer(by_agent: dict[str, dict[str, int]]) -> tuple[str, dict[str, int]] | None:
    """Pick the top agent: most deals, then meetings, then contacted leads."""
    if not by_agent:
        return None
    return max(
        by_agent.items(),
        key=lambda item: (
            item[1]["deals_closed"],
            item[1]["meetings_booked"],
            item[1]["leads_contacted"],
        ),
    )


def render_table(headers: list[str], body: list[list[str]]) -> str:
    """Render a simple GitHub-flavoured Markdown table."""
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(cells) + " |" for cells in body)
    return "\n".join(lines)


def agent_table(by_agent: dict[str, dict[str, int]]) -> str:
    """Per-agent table, sorted by deals closed (then meetings) descending."""
    ordered = sorted(
        by_agent.items(),
        key=lambda item: (-item[1]["deals_closed"], -item[1]["meetings_booked"], item[0]),
    )
    body = [
        [
            name,
            str(m["calls_made"]),
            str(m["calls_answered"]),
            f"{rate(m['calls_answered'], m['calls_made']):.1f}%",
            str(m["leads_assigned"]),
            str(m["leads_contacted"]),
            f"{rate(m['leads_contacted'], m['leads_assigned']):.1f}%",
            str(m["meetings_booked"]),
            str(m["deals_closed"]),
        ]
        for name, m in ordered
    ]
    headers = [
        "Agent", "Calls", "Answered", "Answer rate", "Leads",
        "Contacted", "Contact rate", "Meetings", "Deals",
    ]
    return render_table(headers, body)


def project_table(by_project: dict[str, dict[str, int]]) -> str:
    """Per-project table, sorted by leads assigned descending."""
    ordered = sorted(
        by_project.items(),
        key=lambda item: (-item[1]["leads_assigned"], item[0]),
    )
    body = [
        [
            name,
            str(m["leads_assigned"]),
            str(m["leads_contacted"]),
            f"{rate(m['leads_contacted'], m['leads_assigned']):.1f}%",
            str(m["meetings_booked"]),
            f"{rate(m['meetings_booked'], m['leads_contacted']):.1f}%",
            str(m["deals_closed"]),
        ]
        for name, m in ordered
    ]
    headers = [
        "Project", "Leads", "Contacted", "Contact rate",
        "Meetings", "Meeting conversion", "Deals",
    ]
    return render_table(headers, body)


def build_report(rows: list[dict], report_date: str | None = None) -> str:
    """Build the full Markdown report for the given activity rows."""
    if not rows:
        return "# Daily Activity Report\n\nNo activity rows found in the input file.\n"

    dates = sorted({row["date"] for row in rows if row["date"]})
    if report_date:
        period = report_date
    elif len(dates) == 1:
        period = dates[0]
    elif dates:
        period = f"{dates[0]} to {dates[-1]}"
    else:
        period = date.today().isoformat()

    totals = grand_totals(rows)
    by_agent = aggregate(rows, "agent")
    by_project = aggregate(rows, "project")
    best = top_performer(by_agent)

    lines = [
        "# Daily Activity Report",
        "",
        f"**Period:** {period}  ",
        f"**Agents:** {len(by_agent)}  ",
        f"**Projects:** {len(by_project)}",
        "",
        "## Summary",
        "",
        f"- Calls made: **{totals['calls_made']}** "
        f"(answered {totals['calls_answered']}, "
        f"answer rate {rate(totals['calls_answered'], totals['calls_made']):.1f}%)",
        f"- Leads assigned: **{totals['leads_assigned']}** "
        f"(contacted {totals['leads_contacted']}, "
        f"contact rate {rate(totals['leads_contacted'], totals['leads_assigned']):.1f}%)",
        f"- Meetings booked: **{totals['meetings_booked']}** "
        f"(meeting conversion {rate(totals['meetings_booked'], totals['leads_contacted']):.1f}% of contacted leads)",
        f"- Deals closed: **{totals['deals_closed']}**",
        "",
    ]

    if best is not None:
        name, metrics = best
        lines += [
            "## Top performer",
            "",
            f"**{name}** — {metrics['deals_closed']} deal(s) closed, "
            f"{metrics['meetings_booked']} meeting(s) booked, "
            f"{metrics['leads_contacted']} lead(s) contacted.",
            "",
        ]

    lines += [
        "## By agent",
        "",
        agent_table(by_agent),
        "",
        "## By project",
        "",
        project_table(by_project),
        "",
        "---",
        "",
        "_Generated automatically by report_generator.py. Sample data is fictional._",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a daily sales activity report (Markdown) from a CSV export."
    )
    parser.add_argument("csv_file", type=Path, help="Path to the activity CSV file.")
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="Write the report to this Markdown file (also printed to console).",
    )
    parser.add_argument(
        "--date", default=None,
        help="Report date label to show instead of the dates in the CSV.",
    )
    args = parser.parse_args(argv)

    if not args.csv_file.is_file():
        print(f"Error: file not found: {args.csv_file}", file=sys.stderr)
        return 1

    try:
        rows = load_rows(args.csv_file)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    report = build_report(rows, report_date=args.date)
    print(report)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
        print(f"Report written to {args.output}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
