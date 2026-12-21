# Datajobb-radarn 📡

A data pipeline that collects data-related job ads in Sweden every day and shows which skills employers ask for most.

Data source: [Arbetsförmedlingen JobSearch API](https://jobtechdev.se/en/components/jobsearch) (open data, CC0, no API key needed).

## Architecture

```
JobSearch API  →  fetch_jobs.py  →  data/raw/*.json  →  (SQLite)  →  (analysis)  →  (dashboard)
   source          ingestion          raw storage        step 2        step 3         step 5
```

## Roadmap

- [x] **Step 1 – Ingestion:** fetch job ads from the API and save the raw data
- [ ] **Step 2 – Storage:** load the ads into a SQLite database
- [ ] **Step 3 – Transformation:** extract skills and count them per week and city with SQL
- [ ] **Step 4 – Automation:** run the pipeline daily with GitHub Actions
- [ ] **Step 5 – Dashboard:** a live web page on GitHub Pages
- [ ] **Step 6 – Data quality:** tests and alerts when the data looks wrong

## Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_jobs.py
```

The ads are saved in `data/raw/YYYY-MM-DD.json`.

## Design decisions

- **Raw data is saved untouched first.** If the processing later has a bug, it can be re-run on the raw files without calling the API again.
- **Ads are de-duplicated by id**, since one ad can match several search terms.
- **Retries with increasing wait time** if the API is temporarily unavailable.
