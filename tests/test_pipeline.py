"""Tests for loading, exporting and the quality checks, on a small fake database."""

import csv
import json
import sqlite3
from pathlib import Path

import pytest

import export_summary
import extract_skills
import load_to_db
import quality_checks

SCHEMA = (Path(__file__).resolve().parent.parent / "sql" / "schema.sql").read_text(encoding="utf-8")
TODAY = "2026-12-21"


def fake_ad(ad_id: int, headline="Data Engineer", text="Python och SQL", experience=True):
    return {
        "id": str(ad_id),
        "headline": headline,
        "experience_required": experience,
        "employer": {"name": "Företaget AB"},
        "workplace_address": {"municipality": "Stockholm", "region": "Stockholms län"},
        "publication_date": "2026-12-20T08:00:00",
        "application_deadline": "2027-01-20T23:59:59",
        "webpage_url": f"https://arbetsformedlingen.se/platsbanken/annonser/{ad_id}",
        "description": {"text": text},
    }


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A temporary project folder, so the tests never touch your real data."""
    (tmp_path / "data" / "raw").mkdir(parents=True)
    (tmp_path / "docs" / "data").mkdir(parents=True)
    db = tmp_path / "data" / "jobs.db"
    out = tmp_path / "docs" / "data"

    monkeypatch.setattr(load_to_db, "RAW_DIR", tmp_path / "data" / "raw")
    monkeypatch.setattr(load_to_db, "DB_FILE", db)
    monkeypatch.setattr(extract_skills, "DB_FILE", db)
    monkeypatch.setattr(export_summary, "DB_FILE", db)
    monkeypatch.setattr(export_summary, "OUT_DIR", out)
    monkeypatch.setattr(export_summary, "SUMMARY_FILE", out / "summary.json")
    monkeypatch.setattr(export_summary, "HISTORY_FILE", out / "history.csv")
    monkeypatch.setattr(quality_checks, "DB_FILE", db)
    monkeypatch.setattr(quality_checks, "SUMMARY_FILE", out / "summary.json")
    monkeypatch.setattr(quality_checks, "HISTORY_FILE", out / "history.csv")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    return tmp_path


def write_raw(project, ads, day=TODAY):
    path = project / "data" / "raw" / f"{day}.json"
    path.write_text(json.dumps(ads, ensure_ascii=False), encoding="utf-8")


def run_pipeline(project):
    load_to_db.main()
    extract_skills.main()
    quality_checks.check_data()
    export_summary.main()
    quality_checks.check_outputs()


def test_loading_twice_gives_no_duplicates(project):
    write_raw(project, [fake_ad(1), fake_ad(2)])
    load_to_db.main()
    load_to_db.main()
    conn = sqlite3.connect(project / "data" / "jobs.db")
    assert conn.execute("SELECT COUNT(*) FROM ads").fetchone()[0] == 2


def test_first_and_last_seen(project):
    write_raw(project, [fake_ad(1)], day="2026-12-20")
    write_raw(project, [fake_ad(1)], day="2026-12-21")
    load_to_db.main()
    conn = sqlite3.connect(project / "data" / "jobs.db")
    row = conn.execute("SELECT first_seen, last_seen FROM ads").fetchone()
    assert row == ("2026-12-20", "2026-12-21")


def test_old_database_is_migrated(project):
    """A database from before the junior feature gets the new columns."""
    conn = sqlite3.connect(project / "data" / "jobs.db")
    conn.execute("""CREATE TABLE ads (ad_id TEXT PRIMARY KEY, headline TEXT, employer TEXT,
        occupation TEXT, municipality TEXT, region TEXT, published_at TEXT, deadline TEXT,
        url TEXT, description TEXT, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL)""")
    conn.commit()
    conn.close()
    write_raw(project, [fake_ad(1, headline="Junior Data Engineer")])
    load_to_db.main()
    conn = sqlite3.connect(project / "data" / "jobs.db")
    assert conn.execute("SELECT is_junior FROM ads").fetchone()[0] == 1


def test_full_pipeline_and_rerun_is_idempotent(project):
    ads = [fake_ad(i) for i in range(40)] + [fake_ad(99, headline="Junior BI-utvecklare")]
    write_raw(project, ads)
    run_pipeline(project)
    run_pipeline(project)  # running twice the same day must not duplicate history rows

    summary = json.loads((project / "docs" / "data" / "summary.json").read_text(encoding="utf-8"))
    assert summary["total_ads"] == 41
    assert summary["junior_total"] == 1
    assert summary["skills"][0]["skill"] in {"Python", "SQL"}

    with open(project / "docs" / "data" / "history.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({(r["date"], r["skill"]) for r in rows})


def test_too_few_ads_stops_the_pipeline(project):
    write_raw(project, [fake_ad(i) for i in range(5)])   # far below MIN_ADS
    load_to_db.main()
    extract_skills.main()
    with pytest.raises(quality_checks.QualityError):
        quality_checks.check_data()


def test_broken_skill_extraction_is_caught(project):
    write_raw(project, [fake_ad(i, text="Inga kända verktyg här") for i in range(40)])
    load_to_db.main()
    extract_skills.main()
    with pytest.raises(quality_checks.QualityError):
        quality_checks.check_data()


def test_merge_conflict_in_history_is_caught(project):
    write_raw(project, [fake_ad(i) for i in range(40)])
    run_pipeline(project)
    history = project / "docs" / "data" / "history.csv"
    history.write_text("<<<<<<< HEAD\n" + history.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(quality_checks.QualityError):
        quality_checks.check_outputs()
