#!/usr/bin/env python3
"""scripts/validate_jobs.py — Validate all job markdown files.

Checks:
- Required fields present and non-empty
- company is not generic ("via LinkedIn/Naukri")
- title has no source tails (- Naukri.com, | LinkedIn, etc.)
- category is "it" or "non-it"
- gender_restriction is "none", "male", or "female"
- status is "open" or "closed"
- no duplicates: same job_id appears more than once
- salary_estimated=true only when salary_text is present

Exits 1 if any errors found (fails the build).
"""
from __future__ import annotations
import argparse
import os
import re
import sys
from collections import defaultdict

try:
    import frontmatter  # pip install python-frontmatter
except ImportError:
    print("ERROR: python-frontmatter not installed. Run: pip install python-frontmatter")
    sys.exit(1)

REQUIRED = ["title", "company", "location", "category", "role_category",
            "qualification", "experience", "apply_url", "posted_date"]

GENERIC_COMPANIES = {"via linkedin/naukri", "via linkedin", "via naukri", "via indeed"}
VALID_CATEGORIES  = {"it", "non-it"}
VALID_GENDER      = {"none", "male", "female"}
VALID_STATUS      = {"open", "closed"}

_TAIL_RE = re.compile(
    r"([-|–]\s*Naukri\.com|[-|–]\s*LinkedIn|\d[\d\s\-–]+years?\s*of\s+experience"
    r"|\|\|\s*(freshers?|recent\s+passouts?))",
    re.IGNORECASE
)


def check_file(path: str, errors: list, job_ids: dict):
    with open(path, encoding="utf-8") as f:
        post = frontmatter.load(f)
    meta = post.metadata
    fname = os.path.basename(path)

    # Required fields
    for field in REQUIRED:
        val = meta.get(field, "")
        if not val or str(val).strip() == "":
            errors.append(f"{fname}: missing required field '{field}'")

    # Generic company
    company = str(meta.get("company", "")).lower().strip()
    if company in GENERIC_COMPANIES:
        errors.append(f"{fname}: company is generic ('{meta.get('company')}')")

    # Source tail in title
    title = str(meta.get("title", ""))
    if _TAIL_RE.search(title):
        errors.append(f"{fname}: title contains source tail: {title!r}")

    # Enum fields
    cat = str(meta.get("category", "it")).lower()
    if cat not in VALID_CATEGORIES:
        errors.append(f"{fname}: invalid category '{cat}' (must be it or non-it)")

    gender = str(meta.get("gender_restriction", "none")).lower()
    if gender not in VALID_GENDER:
        errors.append(f"{fname}: invalid gender_restriction '{gender}'")

    status = str(meta.get("status", "open")).lower()
    if status not in VALID_STATUS:
        errors.append(f"{fname}: invalid status '{status}'")

    # salary_estimated without salary_text
    if meta.get("salary_estimated") and not meta.get("salary_text"):
        errors.append(f"{fname}: salary_estimated=true but salary_text is empty")

    # Duplicate job_id tracking
    jid = meta.get("job_id", "")
    if jid:
        job_ids[jid].append(fname)


def main():
    ap = argparse.ArgumentParser(description="Validate job markdown files")
    ap.add_argument("dir", help="Directory containing job .md files")
    ap.add_argument("--warn-only", action="store_true",
                    help="Print errors but exit 0 (don't fail the build)")
    args = ap.parse_args()

    errors: list[str] = []
    job_ids: dict[str, list] = defaultdict(list)

    for fname in sorted(os.listdir(args.dir)):
        if not fname.endswith(".md"):
            continue
        check_file(os.path.join(args.dir, fname), errors, job_ids)

    # Duplicate job_id check
    for jid, files in job_ids.items():
        if len(files) > 1:
            errors.append(f"DUPLICATE job_id '{jid}': {', '.join(files)}")

    if errors:
        print(f"\n=== validate_jobs: {len(errors)} error(s) ===")
        for e in errors:
            print(f"  ERROR: {e}")
        if not args.warn_only:
            sys.exit(1)
    else:
        print(f"validate_jobs: OK — {sum(1 for f in os.listdir(args.dir) if f.endswith('.md'))} files checked")


if __name__ == "__main__":
    main()
