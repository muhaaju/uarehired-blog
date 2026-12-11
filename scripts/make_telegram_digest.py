#!/usr/bin/env python3
"""scripts/make_telegram_digest.py — Generate telegram/YYYY-MM-DD.txt digest files.

For the most recent date with jobs, writes a text file with:
  - Date heading
  - 5-8 job lines (title, company, location)
  - Day page URL
  - Gender-restricted jobs are excluded

Usage:
    python scripts/make_telegram_digest.py content/jobs/ telegram/
"""
from __future__ import annotations
import argparse
import os
import re
from collections import defaultdict
from datetime import date

try:
    import frontmatter
except ImportError:
    print("ERROR: pip install python-frontmatter")
    import sys; sys.exit(1)

BLOG_BASE = "https://uarehired.muhammedajas.com"
MAX_JOBS  = 8
MIN_JOBS  = 5


def load_jobs_by_date(jobs_dir: str) -> dict[str, list]:
    by_date: dict[str, list] = defaultdict(list)
    for fname in sorted(os.listdir(jobs_dir)):
        if not fname.endswith(".md"):
            continue
        path = os.path.join(jobs_dir, fname)
        with open(path, encoding="utf-8") as f:
            post = frontmatter.load(f)
        meta = post.metadata
        # Skip gender-restricted
        if str(meta.get("gender_restriction", "none")).lower() != "none":
            continue
        # Skip closed
        if str(meta.get("status", "open")).lower() == "closed":
            continue
        d = str(meta.get("posted_date", ""))
        if not d:
            m = re.match(r"(\d{4}-\d{2}-\d{2})", fname)
            d = m.group(1) if m else ""
        if d:
            by_date[d].append(meta)
    return by_date


def build_digest(day: str, jobs: list) -> str:
    # IT jobs first, then non-IT
    it    = [j for j in jobs if str(j.get("category", "it")).lower() == "it"]
    nonit = [j for j in jobs if str(j.get("category", "it")).lower() == "non-it"]
    ordered = it + nonit

    # Pick up to MAX_JOBS
    picks = ordered[:MAX_JOBS]

    day_url = f"{BLOG_BASE}/days/{day}/"
    lines = [
        f"🧑‍💻 IT Jobs for Kerala Freshers — {day}",
        f"{len(it)} IT opening{'s' if len(it) != 1 else ''}"
        + (f", {len(nonit)} non-IT" if nonit else ""),
        "",
    ]
    for j in picks:
        title   = j.get("title", "")
        company = j.get("company", "")
        loc     = j.get("location_city") or j.get("location", "")
        salary  = j.get("salary_text", "")
        sal_str = f" · {salary}" if salary else ""
        lines.append(f"• {title} @ {company}, {loc}{sal_str}")

    lines += ["", f"🔗 Full list: {day_url}", "", "📲 Follow @uarehired for daily alerts"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs_dir",    help="content/jobs/")
    ap.add_argument("telegram_dir", help="telegram/")
    ap.add_argument("--date", default="", help="Specific date (YYYY-MM-DD); default: most recent")
    args = ap.parse_args()

    os.makedirs(args.telegram_dir, exist_ok=True)
    by_date = load_jobs_by_date(args.jobs_dir)
    if not by_date:
        print("No jobs found.")
        return

    target_date = args.date or max(by_date)
    jobs = by_date.get(target_date, [])
    if not jobs:
        print(f"No jobs for {target_date}")
        return

    text = build_digest(target_date, jobs)
    out_path = os.path.join(args.telegram_dir, f"{target_date}.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Written: {out_path}")
    print(text)


if __name__ == "__main__":
    main()
