"""
Step 6 – Data quality: check the data before and after export.

Two kinds of results:
  ERROR   – something is clearly wrong. The pipeline stops, nothing is
            exported, GitHub marks the run red and emails you.
  WARNING – something looks unusual but may be real. The pipeline goes on,
            and GitHub shows a yellow warning on the run.

Run on its own:
    python src/quality_checks.py
"""

import csv
import json
import os
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "jobs.db"
SUMMARY_FILE = ROOT / "docs" / "data" / "summary.json"
HISTORY_FILE = ROOT / "docs" / "data" / "history.csv"

# Thresholds – tune these when you know your data better
MIN_ADS = 30                    # fewer open ads than this = the fetch probably failed
MAX_DROP_PCT = 50               # a drop larger than this vs. the last run = suspicious
MIN_SKILL_COVERAGE_PCT = 50     # at least this share of ads should mention a skill
MAX_MISSING_PCT = 10            # max share of ads missing employer or region

HISTORY_COLUMNS = ["date", "skill", "category", "ads", "total_ads"]
SUMMARY_KEYS = {"updated", "total_ads", "skills", "junior_total", "junior_ads", "pairs", "regions"}


class QualityError(Exception):
    """Raised when at least one check fails, so the pipeline stops."""


class Report:
    """Collects the result of every check and prints them in a readable way."""

    def __init__(self, title: str):
        self.title = title
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.passed: list[str] = []

    def check(self, ok: bool, message: str, severity: str = "error") -> None:
        if ok:
            self.passed.append(message)
        elif severity == "warning":
            self.warnings.append(message)
        else:
            self.errors.append(message)

    def finish(self) -> None:
        on_github = os.environ.get("GITHUB_ACTIONS") == "true"
        print(f"{self.title}: {len(self.passed)} passed, "
              f"{len(self.warnings)} warnings, {len(self.errors)} errors")
        for message in self.passed:
            print(f"  OK       {message}")
        for message in self.warnings:
            # This special format shows up as a yellow annotation on GitHub
            print(f"::warning::{message}" if on_github else f"  WARNING  {message}")
        for message in self.errors:
            print(f"::error::{message}" if on_github else f"  ERROR    {message}")
        if self.errors:
            raise QualityError(f"{len(self.errors)} data quality check(s) failed – stopping.")


# ---------- Checks on the database (before export) ----------

def last_total_in_history() -> int | None:
    """Number of open ads on the previous run, read from history.csv."""
    if not HISTORY_FILE.exists():
        return None
    with open(HISTORY_FILE, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r.get("date") != date.today().isoformat()]
    if not rows:
        return None
    latest = max(r["date"] for r in rows)
    return int(next(r["total_ads"] for r in rows if r["date"] == latest))


def check_database(conn) -> Report:
    report = Report("Database checks")
    snapshot = conn.execute("SELECT MAX(last_seen) FROM ads").fetchone()[0]
    report.check(snapshot is not None, "the database contains ads")
    if snapshot is None:
        report.finish()

    def scalar(sql, *params):
        return conn.execute(sql, params).fetchone()[0]

    total = scalar("SELECT COUNT(*) FROM ads WHERE last_seen = ?", snapshot)

    # 1. Volume: did we get a normal amount of data?
    report.check(total >= MIN_ADS, f"at least {MIN_ADS} open ads (got {total})")

    previous = last_total_in_history()
    if previous:
        drop = 100 * (previous - total) / previous
        report.check(drop <= MAX_DROP_PCT,
                     f"open ads did not drop more than {MAX_DROP_PCT}% "
                     f"(previous run {previous}, now {total})", severity="warning")

    # 2. Freshness: is the data from today?
    if os.environ.get("GITHUB_ACTIONS") == "true":
        report.check(snapshot == date.today().isoformat(),
                     f"the data is from today (latest fetch {snapshot})")

    # 3. Completeness: are required fields filled in?
    missing_headline = scalar(
        "SELECT COUNT(*) FROM ads WHERE last_seen = ? AND (headline IS NULL OR headline = '')", snapshot)
    report.check(missing_headline == 0, f"every ad has a headline ({missing_headline} missing)")

    for column in ["employer", "region"]:
        missing = scalar(f"SELECT COUNT(*) FROM ads WHERE last_seen = ? AND {column} IS NULL", snapshot)
        pct = 100 * missing / max(total, 1)
        report.check(pct <= MAX_MISSING_PCT,
                     f"at most {MAX_MISSING_PCT}% of ads miss {column} ({pct:.0f}%)", severity="warning")

    # 4. Validity: are the dates sensible?
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    future = scalar("SELECT COUNT(*) FROM ads WHERE last_seen = ? AND published_at > ?", snapshot, tomorrow)
    report.check(future == 0, f"no ad is published in the future ({future} found)")

    # 5. Consistency: every skill row points to an existing ad
    orphans = scalar("""SELECT COUNT(*) FROM skill_mentions sm
                        LEFT JOIN ads a ON a.ad_id = sm.ad_id WHERE a.ad_id IS NULL""")
    report.check(orphans == 0, f"every skill mention belongs to an ad ({orphans} orphans)")

    # 6. Did the skill extraction work? If the regex broke, coverage would collapse
    with_skill = scalar("""SELECT COUNT(DISTINCT sm.ad_id) FROM skill_mentions sm
                           JOIN ads a ON a.ad_id = sm.ad_id WHERE a.last_seen = ?""", snapshot)
    coverage = 100 * with_skill / max(total, 1)
    report.check(coverage >= MIN_SKILL_COVERAGE_PCT,
                 f"at least {MIN_SKILL_COVERAGE_PCT}% of ads mention a skill ({coverage:.0f}%)")

    report.finish()
    return report


# ---------- Checks on the exported files (after export) ----------

def check_outputs() -> Report:
    report = Report("Output checks")

    # summary.json must be valid JSON with the keys the dashboard needs
    try:
        summary = json.loads(SUMMARY_FILE.read_text(encoding="utf-8"))
        missing = SUMMARY_KEYS - summary.keys()
        report.check(not missing, f"summary.json has all keys (missing: {sorted(missing) or 'none'})")
        report.check(summary.get("total_ads", 0) > 0, "summary.json has a positive ad count")
    except (OSError, json.JSONDecodeError) as error:
        report.check(False, f"summary.json can be read as JSON ({error})")

    # history.csv must be a clean CSV – this catches git merge conflicts
    text = HISTORY_FILE.read_text(encoding="utf-8-sig") if HISTORY_FILE.exists() else ""
    conflict = any(m in text for m in ("<<<<<<<", "=======", ">>>>>>>"))
    report.check(not conflict, "history.csv contains no git conflict markers")

    rows = list(csv.DictReader(text.splitlines()))
    header_ok = bool(text) and text.splitlines()[0].split(",") == HISTORY_COLUMNS
    report.check(header_ok, "history.csv has the expected header")

    if header_ok:
        keys = [(r["date"], r["skill"]) for r in rows]
        report.check(len(keys) == len(set(keys)), "history.csv has one row per date and skill")
        bad_numbers = [r for r in rows if not (r["ads"].isdigit() and r["total_ads"].isdigit()
                                               and int(r["ads"]) <= int(r["total_ads"]))]
        report.check(not bad_numbers, f"history.csv numbers are valid ({len(bad_numbers)} bad rows)")
        bad_dates = []
        for r in rows:
            try:
                datetime.strptime(r["date"], "%Y-%m-%d")
            except ValueError:
                bad_dates.append(r["date"])
        report.check(not bad_dates, f"history.csv dates are valid ({len(bad_dates)} bad)")

    report.finish()
    return report


def check_data() -> None:
    """Pipeline step: run the database checks."""
    conn = sqlite3.connect(DB_FILE)
    try:
        check_database(conn)
    finally:
        conn.close()


def main() -> None:
    check_data()
    check_outputs()


if __name__ == "__main__":
    main()
