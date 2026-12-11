#!/usr/bin/env python3
"""scripts/make_day_stubs.py — Create content/days/YYYY-MM-DD/index.md stubs.

For each unique date in content/jobs/, ensures a stub page exists so Hugo
generates /days/YYYY-MM-DD/ as a permanent URL.
"""
from __future__ import annotations
import argparse
import os
import re

try:
    import frontmatter
except ImportError:
    # Minimal fallback: read just the date line
    frontmatter = None


def get_date(path: str) -> str | None:
    # Try to extract from filename first (reliable)
    m = re.match(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
    if m:
        return m.group(1)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs_dir",  help="content/jobs/")
    ap.add_argument("days_dir",  help="content/days/")
    args = ap.parse_args()

    dates = set()
    for fname in os.listdir(args.jobs_dir):
        if fname.endswith(".md"):
            d = get_date(fname)
            if d:
                dates.add(d)

    created = 0
    for d in sorted(dates):
        stub_dir = os.path.join(args.days_dir, d)
        stub_path = os.path.join(stub_dir, "index.md")
        if not os.path.exists(stub_path):
            os.makedirs(stub_dir, exist_ok=True)
            with open(stub_path, "w", encoding="utf-8") as f:
                f.write(f"""---
title: "IT Jobs for Kerala Freshers — {d}"
date: {d}T00:00:00+05:30
draft: false
layout: "single"
description: "IT job listings posted on {d} for freshers in Kerala, Bengaluru, Chennai and remote."
---
""")
            print(f"Created: {stub_path}")
            created += 1

    print(f"make_day_stubs: {created} new stub(s) created, {len(dates)} total dates.")


if __name__ == "__main__":
    main()
