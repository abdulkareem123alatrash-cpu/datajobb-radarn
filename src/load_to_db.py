"""
Step 2 – Storage: load the raw JSON files into a SQLite database.

Reads every file in data/raw/, picks out the fields we need and writes
them to data/jobs.db. Safe to run many times: an ad that already exists
is updated instead of duplicated.

Run:
    python src/load_to_db.py
"""

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_FILE = ROOT / "data" / "jobs.db"
SCHEMA_FILE = ROOT / "sql" / "schema.sql"


def get(obj: dict, *keys):
    """Safely read nested fields, e.g. get(ad, "employer", "name").
    Returns None instead of crashing when a field is missing."""
    for key in keys:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


def ad_to_row(ad: dict, seen_date: str) -> dict:
    """Turn one raw ad from the API into one row for the ads table."""
    return {
        "ad_id": str(ad["id"]),
        "headline": ad.get("headline"),
        "employer": get(ad, "employer", "name"),
        "occupation": get(ad, "occupation", "label"),
        "municipality": get(ad, "workplace_address", "municipality"),
        "region": get(ad, "workplace_address", "region"),
        "published_at": ad.get("publication_date"),
        "deadline": ad.get("application_deadline"),
        "url": ad.get("webpage_url"),
        "description": get(ad, "description", "text"),
        "seen": seen_date,
    }


def ad_to_skills(ad: dict) -> list[tuple]:
    """Pick out the skills the employer listed as required or meritorious."""
    rows = []
    for field, requirement in [("must_have", "must"), ("nice_to_have", "nice")]:
        for skill in get(ad, field, "skills") or []:
            label = (skill.get("label") or "").strip()
            if label:
                rows.append((str(ad["id"]), label, requirement))
    return rows


UPSERT_AD = """
INSERT INTO ads (ad_id, headline, employer, occupation, municipality, region,
                 published_at, deadline, url, description, first_seen, last_seen)
VALUES (:ad_id, :headline, :employer, :occupation, :municipality, :region,
        :published_at, :deadline, :url, :description, :seen, :seen)
ON CONFLICT (ad_id) DO UPDATE SET
    headline    = excluded.headline,
    deadline    = excluded.deadline,
    description = excluded.description,
    first_seen  = MIN(ads.first_seen, excluded.first_seen),
    last_seen   = MAX(ads.last_seen,  excluded.last_seen);
"""


def main() -> None:
    raw_files = sorted(RAW_DIR.glob("*.json"))
    if not raw_files:
        print("No raw files found. Run fetch_jobs.py first.")
        return

    conn = sqlite3.connect(DB_FILE)
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

    for path in raw_files:
        seen_date = path.stem  # The file name is the date, e.g. 2026-12-21
        ads = json.loads(path.read_text(encoding="utf-8"))

        conn.executemany(UPSERT_AD, [ad_to_row(ad, seen_date) for ad in ads])
        skills = [row for ad in ads for row in ad_to_skills(ad)]
        conn.executemany("INSERT OR IGNORE INTO ad_skills VALUES (?, ?, ?)", skills)

        print(f"{path.name}: {len(ads)} ads, {len(skills)} skills")

    conn.commit()

    total = conn.execute("SELECT COUNT(*) FROM ads").fetchone()[0]
    print(f"\nDone! The database now holds {total} unique ads ({DB_FILE.name}).")
    conn.close()


if __name__ == "__main__":
    main()
