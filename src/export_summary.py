"""
Step 4 – Export: write small result files that ARE stored in git.

Raw data and the database are not stored in git (they can be re-created).
Instead, each run exports:

  docs/data/summary.json  – today's snapshot, read by the dashboard (step 5)
  docs/data/history.csv   – one row per day and skill, so we can follow
                            trends over time. Grows by ~40 rows per day.

Only ads that were listed on the latest run (last_seen = newest date)
are counted, so the numbers mean "open ads right now".

Run:
    python src/export_summary.py
"""

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "jobs.db"
OUT_DIR = ROOT / "docs" / "data"
SUMMARY_FILE = OUT_DIR / "summary.json"
HISTORY_FILE = OUT_DIR / "history.csv"

HISTORY_COLUMNS = ["date", "skill", "category", "ads", "total_ads"]


def query(conn, sql: str, params=()) -> list[dict]:
    """Run a query and return the rows as a list of dicts."""
    cursor = conn.execute(sql, params)
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def skill_counts(conn, snapshot: str, total: int, junior_only: bool) -> list[dict]:
    """Count how many open ads mention each skill (all ads, or junior ads only)."""
    return query(conn, f"""
        SELECT sm.skill, sm.category, COUNT(*) AS ads,
               ROUND(100.0 * COUNT(*) / MAX(?, 1), 1) AS share_pct
        FROM skill_mentions sm JOIN ads a ON a.ad_id = sm.ad_id
        WHERE a.last_seen = ? {"AND a.is_junior = 1" if junior_only else ""}
        GROUP BY sm.skill, sm.category
        ORDER BY ads DESC, sm.skill
    """, (total, snapshot))


def build_summary(conn, snapshot: str) -> dict:
    total = conn.execute(
        "SELECT COUNT(*) FROM ads WHERE last_seen = ?", (snapshot,)
    ).fetchone()[0]

    skills = skill_counts(conn, snapshot, total, junior_only=False)

    junior_total = conn.execute(
        "SELECT COUNT(*) FROM ads WHERE last_seen = ? AND is_junior = 1", (snapshot,)
    ).fetchone()[0]
    junior_skills = skill_counts(conn, snapshot, junior_total, junior_only=True)

    junior_ads = query(conn, """
        SELECT headline, employer, municipality, region,
               SUBSTR(published_at, 1, 10) AS published,
               SUBSTR(deadline, 1, 10)     AS deadline,
               url
        FROM ads
        WHERE last_seen = ? AND is_junior = 1
        ORDER BY published_at DESC
        LIMIT 50
    """, (snapshot,))

    pairs = query(conn, """
        SELECT s1.skill AS skill_a, s2.skill AS skill_b, COUNT(*) AS ads
        FROM skill_mentions s1
        JOIN skill_mentions s2 ON s1.ad_id = s2.ad_id AND s1.skill < s2.skill
        JOIN ads a ON a.ad_id = s1.ad_id
        WHERE a.last_seen = ?
        GROUP BY s1.skill, s2.skill
        ORDER BY ads DESC
        LIMIT 15
    """, (snapshot,))

    regions = query(conn, """
        SELECT COALESCE(region, 'Unknown') AS region, COUNT(*) AS ads
        FROM ads
        WHERE last_seen = ?
        GROUP BY 1
        ORDER BY ads DESC
        LIMIT 10
    """, (snapshot,))

    employers = query(conn, """
        SELECT employer, COUNT(*) AS ads
        FROM ads
        WHERE last_seen = ? AND employer IS NOT NULL
        GROUP BY employer
        ORDER BY ads DESC
        LIMIT 10
    """, (snapshot,))

    return {
        "updated": snapshot,
        "total_ads": total,
        "skills": skills,
        "junior_total": junior_total,
        "junior_skills": junior_skills,
        "junior_ads": junior_ads,
        "pairs": pairs,
        "regions": regions,
        "employers": employers,
    }


def update_history(summary: dict) -> None:
    """Add today's skill counts to history.csv.
    If the pipeline runs twice on the same day, today's rows are replaced."""
    rows = []
    if HISTORY_FILE.exists():
        # utf-8-sig also accepts the invisible "BOM" character Excel adds when saving
        with open(HISTORY_FILE, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != HISTORY_COLUMNS:
                raise ValueError(
                    f"{HISTORY_FILE.name} has an unexpected header: {reader.fieldnames}. "
                    "Expected: " + ",".join(HISTORY_COLUMNS) + ". "
                    "The file may contain a git merge conflict or have been saved by Excel. "
                    "Restore it with: git checkout origin/main -- docs/data"
                )
            rows = [r for r in reader if r["date"] != summary["updated"]]

    for s in summary["skills"]:
        rows.append({
            "date": summary["updated"],
            "skill": s["skill"],
            "category": s["category"],
            "ads": s["ads"],
            "total_ads": summary["total_ads"],
        })

    rows.sort(key=lambda r: (r["date"], r["skill"]))
    with open(HISTORY_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HISTORY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    conn = sqlite3.connect(DB_FILE)
    snapshot = conn.execute("SELECT MAX(last_seen) FROM ads").fetchone()[0]
    if snapshot is None:
        print("The database is empty. Run the earlier steps first.")
        return

    summary = build_summary(conn, snapshot)
    conn.close()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SUMMARY_FILE.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    update_history(summary)

    print(f"Exported snapshot {snapshot}: {summary['total_ads']} open ads "
          f"({summary['junior_total']} junior), {len(summary['skills'])} skills "
          f"-> {OUT_DIR.relative_to(ROOT) if OUT_DIR.is_relative_to(ROOT) else OUT_DIR}")


if __name__ == "__main__":
    main()
