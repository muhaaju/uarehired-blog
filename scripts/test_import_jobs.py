#!/usr/bin/env python3
"""scripts/test_import_jobs.py: checks for the inbox import, run by the PR build check.

    python scripts/test_import_jobs.py

Writes into a temporary folder only. When python-frontmatter is installed (the workflow installs it), every
imported page is also run through validate_jobs.py, so a record that would fail the daily build is caught here.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from collections import defaultdict

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import import_jobs  # noqa: E402

DAY = "2026-12-14"


def record(**over):
    rec = {
        "slug": "2026-12-14-junior-devops-engineer-reizend",
        "job_id": "abc123def456",
        "title": "Junior DevOps Engineer | 0-2 YRS EXP",
        "company": "REIZEND (P) Ltd",
        "location": "Technopark, Thiruvananthapuram",
        "location_city": "Thiruvananthapuram",
        "area": "Technopark",
        "category": "it",
        "role_category": "DevOps",
        "apply_url": "https://example.com/apply/1",
        "posted_date": DAY,
        "summary": "Entry-level DevOps role.",
    }
    rec.update(over)
    return rec


def run_import(records):
    """Import records into a temp content folder; return (folder, report)."""
    tmp = tempfile.mkdtemp()
    import_jobs.CONTENT_DIR = tmp
    inbox = os.path.join(tmp, "jobs.json")
    with open(inbox, "w", encoding="utf-8") as f:
        json.dump(records, f)
    report: list[str] = []
    import_jobs.import_file(inbox, report)
    return tmp, report


def read(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return f.read()


def main() -> int:
    failures: list[str] = []

    def check(ok: bool, what: str):
        if not ok:
            failures.append(what)

    # 1. The slug in the record is the page name, and the front matter is complete.
    folder, report = run_import([record()])
    name = "2026-12-14-junior-devops-engineer-reizend.md"
    check(os.path.exists(os.path.join(folder, name)), "page uses the slug from the record")
    text = read(folder, name) if os.path.exists(os.path.join(folder, name)) else ""
    check('job_id: "abc123def456"' in text, "job_id from the record is kept")
    check('qualification: "Check the employer\'s posting"' in text, "qualification falls back to the do-not-know default, not to a claim about the employer")
    folder_t, _ = run_import([record(slug="2026-12-14-tail", job_id="tail00000001",
                                     title="Customer Support Engineer - Naukri.com")])
    check('title: "Customer Support Engineer"' in read(folder_t, "2026-12-14-tail.md"),
          "source tail is cut from the title")

    # 2. Without a slug the page name is made from company and title, as before.
    folder, _ = run_import([record(slug="")])
    check(any(n.startswith("2026-12-14-reizend-p-ltd-junior-devops-engineer") for n in os.listdir(folder)),
          "page name is made from company and title when slug is empty")

    # 3. A slug that is not URL-safe is ignored.
    folder, _ = run_import([record(slug="../../evil")])
    check(not any("evil" in n for n in os.listdir(folder)), "unsafe slug is not used")

    # 4. A record missing a required field is skipped and reported, and the others still import.
    folder, report = run_import([record(location=""), record(slug="2026-12-14-second", job_id="zzz999")])
    pages = [n for n in os.listdir(folder) if n.endswith(".md")]
    check(pages == ["2026-12-14-second.md"], "the record without a location is skipped, the other is written")
    check(any("missing location" in line for line in report), "the skip is reported")

    # 5. A job that already has a page is left alone.
    folder, _ = run_import([record()])
    import_jobs.CONTENT_DIR = folder
    again: list[str] = []
    inbox = os.path.join(folder, "again.json")
    with open(inbox, "w", encoding="utf-8") as f:
        json.dump([record()], f)
    import_jobs.import_file(inbox, again)
    check(any(line.startswith("EXISTS") for line in again), "an existing page is not rewritten")

    # 6. Every written page passes validate_jobs.py (when its dependency is installed).
    try:
        import validate_jobs  # noqa: E402
    except SystemExit:
        validate_jobs = None
    if validate_jobs:
        folder, _ = run_import([record(), record(slug="2026-12-14-other", job_id="other0000001",
                                                 title="Customer Support Engineer - Naukri.com")])
        errors: list[str] = []
        ids: dict = defaultdict(list)
        for n in sorted(os.listdir(folder)):
            if n.endswith(".md"):
                validate_jobs.check_file(os.path.join(folder, n), errors, ids)
        errors += [f"duplicate job_id {j}" for j, names in ids.items() if len(names) > 1]
        check(not errors, f"imported pages pass validate_jobs.py: {errors}")
    else:
        print("note: python-frontmatter not installed, validate_jobs.py check skipped")

    if failures:
        print("FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("test_import_jobs: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
