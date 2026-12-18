#!/usr/bin/env python3
"""Fill in the qualification on recent job pages that do not have a real one yet.

The Telegram bot does not send a qualification. Until this script, the blog printed "Not mentioned by the
employer" for every bot job, even when the posting named a degree. This script reads the job's own page
(Technopark and Infopark) and writes what it states:

  found a degree      -> that label, for example "B.Tech / BE / BCA"
  read the page, none -> "Not mentioned by the employer" (we did read it)
  could not read it   -> "Check the employer's posting" (we do not know)

Only pages posted in the last few days are looked at, so older hand-written pages are never touched. A fetch
problem never fails the publish: this script always exits 0.

Usage: python scripts/fill_qualification.py content/jobs/ [--days 4] [--today YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qualification import infopark_job_text, listing_text, qualification_from_text  # noqa: E402

UNKNOWN = "Check the employer's posting"
NOT_STATED = "Not mentioned by the employer"
# Each site has its own reader that returns only the job's own description. Never the whole page: an Infopark
# page carries filter menus and other jobs, and their degrees once landed on the wrong job (a DevOps role got "MBA").
FETCH_HOSTS = ("technopark.in", "infopark.in")
MAX_FETCHES = 40
MIN_TEXT = 80  # shorter than this and it is probably not the posting

_FM_QUAL = re.compile(r'^qualification: "(?P<v>(?:[^"\\]|\\.)*)"\s*$', re.M)
_BODY_QUAL = re.compile(r"^\*\*Qualification:\*\* .*$", re.M)
_POSTED = re.compile(r'^posted_date: "(\d{4}-\d{2}-\d{2})"', re.M)
_URL = re.compile(r'^(?:source_url|apply_url): "([^"]+)"', re.M)


def fetch_html(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; uarehired-blog)"})
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310 (hosts are limited by the caller)
        return resp.read().decode("utf-8", "replace")


def _fetchable(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in FETCH_HOSTS)


def _description(url: str, page_html: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return infopark_job_text(page_html) if host.endswith("infopark.in") else listing_text(page_html)


def _set(text: str, label: str) -> str:
    text = _FM_QUAL.sub(lambda m: f"qualification: {json.dumps(label, ensure_ascii=False)}", text, count=1)
    return _BODY_QUAL.sub(lambda m: f"**Qualification:** {label}", text, count=1)


def fill(content_dir: Path, today: dt.date, days: int = 4, fetch=fetch_html, max_fetches: int = MAX_FETCHES,
         pause: float = 0.4) -> dict:
    oldest = today - dt.timedelta(days=days - 1)
    report = {"filled": 0, "read_none": 0, "unknown": 0, "skipped": 0, "fetches": 0}
    for path in sorted(Path(content_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        q, posted, url = _FM_QUAL.search(text), _POSTED.search(text), _URL.search(text)
        if not (q and posted):
            continue
        if q.group("v") not in (UNKNOWN, NOT_STATED):
            continue
        try:
            when = dt.date.fromisoformat(posted.group(1))
        except ValueError:
            continue
        if not (oldest <= when <= today):
            continue

        new = UNKNOWN
        if url and _fetchable(url.group(1)) and report["fetches"] < max_fetches:
            report["fetches"] += 1
            try:
                body = _description(url.group(1), fetch(url.group(1)))
                if len(body) >= MIN_TEXT:
                    new = qualification_from_text(body) or NOT_STATED
            except Exception as e:  # noqa: BLE001  a bad page must not stop the publish
                print(f"  could not read {path.name}: {type(e).__name__}")
            time.sleep(pause)
        elif url and _fetchable(url.group(1)):
            report["skipped"] += 1
            continue  # over the fetch limit this run: leave it for the next run

        if new == q.group("v"):
            continue
        path.write_text(_set(text, new), encoding="utf-8")
        report["filled" if new not in (UNKNOWN, NOT_STATED) else ("unknown" if new == UNKNOWN else "read_none")] += 1
        print(f"  {path.name}: {q.group('v')} -> {new}")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("content_dir")
    ap.add_argument("--days", type=int, default=4)
    ap.add_argument("--today", default="")
    args = ap.parse_args(argv)
    today = dt.date.fromisoformat(args.today) if args.today else dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    try:
        r = fill(Path(args.content_dir), today, days=args.days)
        print(f"fill_qualification: {r['filled']} filled, {r['read_none']} read with none stated, "
              f"{r['unknown']} unknown, {r['skipped']} left for next run ({r['fetches']} page(s) read)")
    except Exception as e:  # noqa: BLE001
        print(f"fill_qualification: skipped ({type(e).__name__}: {e})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
