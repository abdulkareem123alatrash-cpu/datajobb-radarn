"""
Step 1 – Ingestion: fetch job ads from Arbetsförmedlingen's open JobSearch API.

The script searches for data-related jobs, pages through all results and
saves the raw response as a JSON file in data/raw/, one file per day.

Run:
    python src/fetch_jobs.py
"""

import json
import time
from datetime import date
from pathlib import Path

import requests

API_URL = "https://jobsearch.api.jobtechdev.se/search"

# Search terms that describe the jobs we care about.
SEARCH_TERMS = [
    "data engineer",
    "dataingenjör",
    "data analyst",
    "dataanalytiker",
    "BI-utvecklare",
    "junior data",
    "trainee data",
]

PAGE_SIZE = 100   # The API returns at most 100 ads per request
MAX_OFFSET = 2000  # The API stops paging after about 2,100 hits per search

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def fetch_page(query: str, offset: int) -> dict:
    """Fetch one page of results. Retries a few times if the API fails."""
    params = {"q": query, "limit": PAGE_SIZE, "offset": offset}
    headers = {"accept": "application/json"}

    for attempt in range(1, 4):
        try:
            response = requests.get(API_URL, params=params, headers=headers, timeout=30)
            response.raise_for_status()  # Raises an error on 4xx/5xx
            return response.json()
        except requests.RequestException as error:
            print(f"  Attempt {attempt} failed: {error}")
            time.sleep(2 * attempt)  # Wait a little longer each time

    raise RuntimeError(f"Could not fetch '{query}' at offset {offset}")


def fetch_all(query: str) -> list[dict]:
    """Fetch every ad for one search term, page by page."""
    ads = []
    offset = 0

    while offset <= MAX_OFFSET:
        data = fetch_page(query, offset)
        hits = data.get("hits", [])
        ads.extend(hits)

        total = data.get("total", {}).get("value", 0)
        print(f"  '{query}': {len(ads)} of {total} ads")

        if len(hits) < PAGE_SIZE:  # Last page reached
            break
        offset += PAGE_SIZE
        time.sleep(0.5)  # Be polite to the API

    return ads


def main() -> None:
    all_ads = {}  # Key = ad id, so one ad found by two searches is kept once

    for term in SEARCH_TERMS:
        print(f"Searching for '{term}'...")
        for ad in fetch_all(term):
            all_ads[ad["id"]] = ad

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RAW_DIR / f"{date.today().isoformat()}.json"

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(list(all_ads.values()), f, ensure_ascii=False, indent=2)

    print(f"\nDone! {len(all_ads)} unique ads saved to {out_file}")


if __name__ == "__main__":
    main()
