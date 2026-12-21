"""
Runs the whole pipeline in order. This is what GitHub Actions runs every day.

  1. fetch_jobs      – fetch today's ads from the API
  2. load_to_db      – load them into SQLite
  3. extract_skills  – find skills in the ad texts
  4. export_summary  – write the small result files in docs/data/

If any step fails, the script stops with an error, so GitHub marks
the run as failed and sends you an email.

Run:
    python src/pipeline.py
"""

import time

import export_summary
import extract_skills
import fetch_jobs
import load_to_db

STEPS = [
    ("Fetch ads", fetch_jobs.main),
    ("Load into database", load_to_db.main),
    ("Extract skills", extract_skills.main),
    ("Export summary", export_summary.main),
]


def main() -> None:
    for number, (name, step) in enumerate(STEPS, start=1):
        print(f"\n=== Step {number}/{len(STEPS)}: {name} ===")
        start = time.time()
        step()
        print(f"--- done in {time.time() - start:.1f} s")
    print("\nPipeline finished successfully.")


if __name__ == "__main__":
    main()
