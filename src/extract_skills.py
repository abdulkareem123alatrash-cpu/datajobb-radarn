"""
Step 3 – Transformation: find skills in the ad texts.

Most ads leave the API's skill fields empty and only mention skills in
the free text. This script searches each ad's headline and description
for the skills in skills.py and saves the matches in the table
skill_mentions. It then creates SQL views that summarise the results.

Safe to run many times: the table is rebuilt from scratch on each run.

Run:
    python src/extract_skills.py
"""

import re
import sqlite3
from pathlib import Path

from skills import CASE_SENSITIVE, SKILLS

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "jobs.db"
SCHEMA_FILE = ROOT / "sql" / "schema.sql"
VIEWS_FILE = ROOT / "sql" / "views.sql"


def compile_patterns() -> dict:
    """Turn every skill's regex strings into one compiled pattern (fast to reuse)."""
    compiled = {}
    for skill, (category, patterns) in SKILLS.items():
        flags = 0 if skill in CASE_SENSITIVE else re.IGNORECASE
        compiled[skill] = (category, re.compile("|".join(patterns), flags))
    return compiled


def find_skills(text: str, patterns: dict) -> list[tuple[str, str]]:
    """Return every (skill, category) mentioned in the text."""
    return [
        (skill, category)
        for skill, (category, pattern) in patterns.items()
        if pattern.search(text)
    ]


def main() -> None:
    if not DB_FILE.exists():
        print("No database found. Run fetch_jobs.py and load_to_db.py first.")
        return

    conn = sqlite3.connect(DB_FILE)
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    patterns = compile_patterns()

    ads = conn.execute("SELECT ad_id, headline, description FROM ads").fetchall()

    rows = []
    for ad_id, headline, description in ads:
        text = f"{headline or ''}\n{description or ''}"
        for skill, category in find_skills(text, patterns):
            rows.append((ad_id, skill, category))

    # Rebuild the table so the result always matches the current dictionary
    conn.execute("DELETE FROM skill_mentions")
    conn.executemany("INSERT INTO skill_mentions VALUES (?, ?, ?)", rows)
    conn.executescript(VIEWS_FILE.read_text(encoding="utf-8"))
    conn.commit()

    ads_with_skill = len({row[0] for row in rows})
    print(f"Found {len(rows)} skill mentions in {ads_with_skill} of {len(ads)} ads.\n")

    print("Top 15 skills:")
    print(f"{'Skill':<20}{'Ads':>6}{'Share':>9}")
    for skill, n_ads, share in conn.execute(
        "SELECT skill, ads, share_pct FROM v_skill_counts LIMIT 15"
    ):
        print(f"{skill:<20}{n_ads:>6}{share:>8.1f}%")

    conn.close()


if __name__ == "__main__":
    main()
