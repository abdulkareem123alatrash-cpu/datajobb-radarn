# Datajobb-radarn 📡

A data pipeline that collects data-related job ads in Sweden every day and shows which skills employers ask for most.

Data source: [Arbetsförmedlingen JobSearch API](https://jobtechdev.se/en/components/jobsearch) (open data, CC0, no API key needed).

## Architecture

```
JobSearch API → fetch_jobs.py → data/raw/*.json → load_to_db.py → SQLite → extract_skills.py → SQL views → (dashboard)
    source         ingestion       raw storage        storage                 transformation      analysis     step 5
```

## Roadmap

- [x] **Step 1 – Ingestion:** fetch job ads from the API and save the raw data
- [x] **Step 2 – Storage:** load the ads into a SQLite database
- [x] **Step 3 – Transformation:** extract skills and count them per week and city with SQL
- [ ] **Step 4 – Automation:** run the pipeline daily with GitHub Actions
- [ ] **Step 5 – Dashboard:** a live web page on GitHub Pages
- [ ] **Step 6 – Data quality:** tests and alerts when the data looks wrong

## Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_jobs.py    # 1. fetch today's ads  -> data/raw/YYYY-MM-DD.json
python src/load_to_db.py    # 2. load them into SQL -> data/jobs.db
python src/extract_skills.py # 3. find skills in the ad texts + build SQL views
```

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

## Example questions the views answer

```sql
SELECT * FROM v_skill_counts LIMIT 10;                       -- most requested skills
SELECT * FROM v_skill_pairs  LIMIT 10;                       -- skills that go together
SELECT * FROM v_skill_by_region WHERE region LIKE 'Stockholm%';
```

## Known limitations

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
- **Skills live in their own table** (one row per ad and skill), so counting them is a simple `GROUP BY`.
