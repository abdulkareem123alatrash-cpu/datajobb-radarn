# Datajobb-radarn 📡

[![Tests](https://github.com/abdulkareem123alatrash-cpu/datajobb-radarn/actions/workflows/tests.yml/badge.svg)](https://github.com/abdulkareem123alatrash-cpu/datajobb-radarn/actions/workflows/tests.yml) [![Daily pipeline](https://github.com/abdulkareem123alatrash-cpu/datajobb-radarn/actions/workflows/daily-pipeline.yml/badge.svg)](https://github.com/abdulkareem123alatrash-cpu/datajobb-radarn/actions/workflows/daily-pipeline.yml)

A data pipeline that collects data-related job ads in Sweden every day and shows which skills employers ask for most.

**👉 Live dashboard: [abdulkareem123alatrash-cpu.github.io/datajobb-radarn](https://abdulkareem123alatrash-cpu.github.io/datajobb-radarn/)**

Data source: [Arbetsförmedlingen JobSearch API](https://jobtechdev.se/en/components/jobsearch) (open data, CC0, no API key needed).

## Architecture

```
JobSearch API → fetch_jobs.py → data/raw/*.json → load_to_db.py → SQLite → extract_skills.py → SQL views → export_summary.py → docs/ (GitHub Pages)
    source         ingestion       raw storage        storage                 transformation      analysis        export              dashboard
```

## Roadmap

- [x] **Step 1 – Ingestion:** fetch job ads from the API and save the raw data
- [x] **Step 2 – Storage:** load the ads into a SQLite database
- [x] **Step 3 – Transformation:** extract skills and count them per week and city with SQL
- [x] **Step 4 – Automation:** run the pipeline daily with GitHub Actions
- [x] **Step 5 – Dashboard:** a live web page on GitHub Pages
- [x] **Step 6 – Data quality:** tests and alerts when the data looks wrong

## Run it yourself

```bash
pip install -r requirements.txt
python src/pipeline.py      # runs all steps below in order
```

Or one step at a time:

```bash
python src/fetch_jobs.py    # 1. fetch today's ads  -> data/raw/YYYY-MM-DD.json
python src/load_to_db.py    # 2. load them into SQL -> data/jobs.db
python src/extract_skills.py # 3. find skills in the ad texts + build SQL views
python src/export_summary.py # 4. export results -> docs/data/
```

## Automation

A [GitHub Actions workflow](.github/workflows/daily-pipeline.yml) runs the whole pipeline every morning at 05:17 UTC on GitHub's servers and commits the results:

| File | Content | In git? |
|---|---|---|
| `data/raw/*.json` | Raw API responses | No – can be re-created |
| `data/jobs.db` | SQLite database | No – can be re-created |
| `docs/data/summary.json` | Today's snapshot: skills, skill pairs, regions, employers | Yes |
| `docs/data/history.csv` | One row per day and skill – the trend over time | Yes |

The workflow can also be started by hand under **Actions → Daily pipeline → Run workflow**.

Example SQL questions are in [`sql/example_queries.sql`](sql/example_queries.sql).

## Data model

```
ads                           ad_skills
---------------------         ----------------------
ad_id (PK)        1 ───── *   ad_id (FK)
headline                      skill
employer                      requirement (must/nice)
municipality, region
published_at, deadline
first_seen, last_seen
```

```
skill_mentions                (built by extract_skills.py from the ad text)
----------------------
ad_id (FK), skill, category
```

`first_seen` and `last_seen` record when an ad first appeared and when it was last listed, so we can later measure how long ads stay open.

## Data quality and testing

**Quality checks run inside the pipeline** ([`src/quality_checks.py`](src/quality_checks.py)). An *error* stops the pipeline before anything is saved, so a bad day can never overwrite good data; a *warning* lets it continue but shows up as a yellow annotation on GitHub.

| Check | Type | Catches |
|---|---|---|
| At least 30 open ads | Error | The API failed or returned nothing |
| Not more than 50% fewer ads than the last run | Warning | A partial or broken fetch |
| Data is from today | Error | A stale run |
| Every ad has a headline; few miss employer/region | Error / Warning | Changes in the API's format |
| No ads published in the future | Error | Broken dates |
| Every skill mention belongs to an ad | Error | Broken joins |
| At least 50% of ads mention a skill | Error | A broken skill dictionary or regex |
| `summary.json` is valid and complete | Error | A dashboard that would break |
| `history.csv` has no git conflict markers, a valid header and one row per date and skill | Error | Corrupt history (this happened once, so now it is tested) |

**Unit and integration tests** ([`tests/`](tests/), 35 tests with pytest) cover the skill regexes (including Swedish compound words and false matches like "JavaScript" ≠ Java), the junior rule, idempotent loading, the database migration and the quality checks themselves. They run on every push ([Tests workflow](.github/workflows/tests.yml)) and before every daily run.

```bash
pip install -r requirements-dev.txt
pytest -v
```

## Dashboard

The dashboard in [`docs/`](docs/) is plain HTML, CSS and JavaScript with no libraries. It reads `docs/data/summary.json` and `docs/data/history.csv`, and is served by GitHub Pages, so it updates by itself every time the daily pipeline commits new data.

It shows the key numbers, the most requested skills (filterable by category, for all ads or junior ads only), a list of open junior jobs with links, the trend over time, skills that appear together, and where the jobs are. It supports light and dark mode and works on phones.

To preview it locally (browsers block reading data files from `file://`):

```bash
cd docs
python -m http.server 8000
# open http://localhost:8000
```

## Junior jobs

An ad is marked as junior (`ads.is_junior = 1`) when:

1. the headline contains words like *junior, trainee, graduate, nyexaminerad* or *entry level*, **or**
2. the employer states that no experience is required (`experience_required = false` in the API),

**unless** the headline contains *senior, lead, principal, arkitekt/architect, chef, manager* or *expert*.

The dashboard shows which skills junior ads ask for, and lists the open junior jobs by region with a link to each ad.

Older databases get the two new columns automatically through a small migration in `load_to_db.py` (`ALTER TABLE ... ADD COLUMN`).

## Example questions the views answer

```sql
SELECT * FROM v_skill_counts LIMIT 10;                       -- most requested skills
SELECT * FROM v_skill_pairs  LIMIT 10;                       -- skills that go together
SELECT * FROM v_skill_by_region WHERE region LIKE 'Stockholm%';
```

## Known limitations

- Junior detection is rule-based: an ad that says "1–2 years of experience" only in the text may be missed.
- Keyword matching cannot tell "required" from "nice to have", or "we do NOT use X".
- Very short or ambiguous names (R, Go) are left out to avoid false matches.
- The API returns at most ~2,100 hits per search term.

## Design decisions

- **Raw data is saved untouched first.** If the processing later has a bug, it can be re-run on the raw files without calling the API again.
- **Ads are de-duplicated by id**, since one ad can match several search terms.
- **Retries with increasing wait time** if the API is temporarily unavailable.
- **The load step is idempotent:** running it twice gives the same result, thanks to `ON CONFLICT ... DO UPDATE` (upsert).
- **Skills are found in the free text with regular expressions**, because most ads leave the API's skill fields empty. The dictionary lives in [`src/skills.py`](src/skills.py) and is easy to extend.
- **Swedish compound words are handled:** patterns like `\bpython` have no end boundary, so "Pythonutvecklare" matches, while ambiguous words (`scala`, `java`, `excel`) keep it to avoid false hits like "scalable", "JavaScript" or "excellent".
- **Analysis lives in SQL views** ([`sql/views.sql`](sql/views.sql)): skill counts, skills per region, per week, and which skills appear together.
- **Only small, aggregated results are versioned.** The history file grows by about 40 rows a day, while raw data would grow by tens of thousands.
- **Re-runs are safe:** running the export twice on the same day replaces that day's rows instead of duplicating them.
- **Skills live in their own table** (one row per ad and skill), so counting them is a simple `GROUP BY`.
