# Daily Report Generator

A small Python tool that turns a CSV export of daily sales activity into a clean Markdown summary report — totals, per-agent and per-project tables, contact and meeting conversion rates, and the top performer.

## The problem

In a real-estate sales operation, the daily activity report (calls, leads contacted, meetings booked, deals closed — per agent and per project) used to be assembled by hand from raw exports, and it took most of a workday. This automation does the same job from a single CSV file in seconds, so the report is ready in minutes instead of end-of-day.

This repo is a sanitized demo of that automation. **All sample data is fictional** — demo agents, demo projects, invented numbers.

## Features

- Overall summary: calls, answer rate, leads, contact rate, meetings, meeting conversion, deals
- Per-agent table sorted by deals closed, then meetings booked
- Per-project table sorted by leads assigned
- Top performer of the period (most deals, then meetings, then contacted leads)
- Handles blank or missing numeric cells gracefully (treated as 0)
- Markdown output you can paste into Slack, email, or a wiki
- Python 3 standard library only — nothing to install

## How to run

```bash
python3 report_generator.py sample_data/daily_activity.csv
```

To also save the report to a file:

```bash
python3 report_generator.py sample_data/daily_activity.csv -o output/report.md
```

Run the tests:

```bash
python3 -m unittest
```

## Sample output

```markdown
# Daily Activity Report

**Period:** 2026-01-05 to 2026-01-07
**Agents:** 5
**Projects:** 3

## Summary

- Calls made: **1360** (answered 680, answer rate 50.0%)
- Leads assigned: **342** (contacted 255, contact rate 74.6%)
- Meetings booked: **58** (meeting conversion 22.7% of contacted leads)
- Deals closed: **5**

## Top performer

**Agent E** — 2 deal(s) closed, 21 meeting(s) booked, 52 lead(s) contacted.

## By agent

| Agent | Calls | Answered | Answer rate | Leads | Contacted | Contact rate | Meetings | Deals |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Agent E | 284 | 131 | 46.1% | 70 | 52 | 74.3% | 21 | 2 |
| Agent C | 231 | 149 | 64.5% | 67 | 46 | 68.7% | 13 | 2 |
...
```

The full generated example is in [`examples/sample_report.md`](examples/sample_report.md).

## Input format

One row per agent / project / day:

| Column | Description |
| --- | --- |
| `date` | Activity date (`YYYY-MM-DD`) |
| `agent` | Sales agent name |
| `project` | Project the activity belongs to |
| `calls_made` | Outbound calls attempted |
| `calls_answered` | Calls that were answered |
| `leads_assigned` | New leads assigned |
| `leads_contacted` | Leads actually contacted |
| `meetings_booked` | Meetings booked |
| `deals_closed` | Deals closed |

Blank numeric cells are treated as 0, so partial exports still produce a report.

## Tech

Python 3 (standard library only: `csv`, `collections`, `argparse`, `datetime`, `pathlib`), `unittest` for tests.

## Architecture

The tool is a single Python script with no external dependencies. It parses and validates the CSV activity export, aggregates the numbers by agent and by project, computes contact and meeting conversion rates, and renders the result as a Markdown daily report.

```mermaid
flowchart LR
    A[CSV activity export] --> B[Parse and validate rows]
    B --> C[Aggregate by agent and project]
    C --> D[Compute rates and top performer]
    D --> E[Markdown daily report]
```

## Project structure

```
report_generator.py            # the tool
sample_data/daily_activity.csv # fictional sample input (36 rows)
examples/sample_report.md      # generated example output
tests/test_report_generator.py # unit tests
```
