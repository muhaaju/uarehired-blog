#!/usr/bin/env python3
"""scripts/import_jobs.py — Import jobs from JSON inbox files into Hugo content/jobs/.

Input format (array of objects):
{
  "title": "Junior DevOps Engineer",
  "company": "REIZEND (P) Ltd",
  "location": "Technopark, Thiruvananthapuram, Kerala",
  "location_city": "Thiruvananthapuram",
  "location_state": "Kerala",
  "area": "Technopark",
  "category": "it",
  "role_category": "Cloud",
  "qualification": "B.Tech / BE (CS / IT / ECE or related)",
  "experience": "0-2 years",
  "gender_restriction": "none",
  "salary_text": "4-6 LPA",
  "salary_estimated": false,
  "apply_url": "https://technopark.in/job-details/34793",
  "source_name": "technopark.in",
  "source_url": "https://technopark.in/job-details/34793",
  "posted_date": "2026-12-12",
  "last_date": "",
  "summary": "...",
  "tags": ["Kerala", "Cloud", "Fresher"],
  "locations": ["Kerala", "Thiruvananthapuram"],
  "roles": ["Cloud"],
  "is_mnc": false,
  "slug": "2026-12-12-junior-devops-engineer-reizend"   (optional: the page name; made from the company and title if left out)
}

Only title, company, location, role_category and apply_url are needed. Experience falls back to "Not mentioned by the employer";
qualification falls back to "Check the employer's posting" until fill_qualification.py reads the posting. A record that cannot pass validate_jobs.py is skipped and listed in the report.

Usage:
    python scripts/import_jobs.py data/inbox/jobs_2026-12-13.json [...]
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date

CONTENT_DIR = os.path.join(os.path.dirname(__file__), "..", "content", "jobs")

# Source-name tails to strip from titles
_TAIL_PATTERNS = [
    r"\s*[-|–]\s*Naukri\.com$",
    r"\s*[-|–]\s*LinkedIn$",
    r"\s*[-|–]\s*Indeed\.com$",
    r"\s*\|?\s*\d[\d\s\-–]*years?\s*(of\s+experience)?",
    r"\s*\(?\s*freshers?\s*\)?",
    r"\s*\(?\s*recent\s+passouts?\s*\)?",
    r"\s*\|\|?\s*\d[\d\-–]+\s*yr",
    r"\s*[\|\|]+\s*(freshers?|recent\s+passouts?)$",
]
_TAIL_RE = re.compile("|".join(_TAIL_PATTERNS), re.IGNORECASE)

# The same pattern validate_jobs.py rejects. A title that still has one of these after clean_title()
# would fail the whole build, so it is cut here instead.
_VALIDATE_TAIL_RE = re.compile(
    r"([-|–]\s*Naukri\.com|[-|–]\s*LinkedIn|\d[\d\s\-–]+years?\s*of\s+experience"
    r"|\|\|\s*(freshers?|recent\s+passouts?))",
    re.IGNORECASE,
)

# Shown until scripts/fill_qualification.py reads the posting (or the record carries one): we do not know, so we do not say the employer left it out.
UNKNOWN_QUALIFICATION = "Check the employer's posting"

# validate_jobs.py needs these non-empty. (qualification and experience have defaults, so they are not listed.)
REQUIRED_TO_IMPORT = ("location", "role_category", "apply_url")

# An optional "slug" in the inbox record sets the page name. The Telegram bot uses it so that the link it posts
# matches the page this script writes.
_SLUG_OK = re.compile(r"^[a-z0-9][a-z0-9-]{0,120}$")

GENERIC_COMPANIES = {"via linkedin/naukri", "via linkedin", "via naukri", "via indeed"}

VALID_CATEGORIES        = {"it", "non-it"}
VALID_GENDER_RESTRICTION = {"none", "male", "female"}
VALID_AREAS              = {"Technopark", "Infopark", "Cyberpark", "SmartCity", "Remote", "Other"}


def normalise_role(role: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", role.lower()).strip("-")


def make_job_id(company: str, role: str, location: str) -> str:
    raw = f"{company.lower()}|{normalise_role(role)}|{location.lower()}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def clean_title(title: str, company: str) -> str:
    title = _TAIL_RE.sub("", title).strip()
    # Also strip the company name from the end if it appears there
    company_slug = re.escape(company.strip())
    title = re.sub(rf"\s*[-–|]\s*{company_slug}$", "", title, flags=re.IGNORECASE).strip()
    return title


def make_slug(job: dict, post_date: str) -> str:
    raw = f"{job['company']} {job['title']}".lower()
    slug = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)[:60].rstrip("-")
    return f"{post_date}-{slug}"


def render_frontmatter(job: dict, slug: str, post_date: str) -> str:
    loc_tags = job.get("locations", [])
    roles    = job.get("roles", [job.get("role_category", "")])
    tags     = list({job.get("role_category", ""), *loc_tags, "Fresher"} - {""})
    tags     = sorted(set(tags) | set(job.get("tags", [])))

    lines = [
        "---",
        f'title: {json.dumps(job["title"])}',
        f'date: {post_date}T00:00:00+05:30',
        "draft: false",
        "",
        f'company: {json.dumps(job["company"])}',
        f'location: {json.dumps(job.get("location", ""))}',
        f'location_city: {json.dumps(job.get("location_city", ""))}',
        f'location_state: {json.dumps(job.get("location_state", ""))}',
        f'area: {json.dumps(job.get("area", "Other"))}',
        "",
        f'category: {json.dumps(job.get("category", "it"))}',
        f'job_type: {json.dumps(job.get("job_type", ""))}',  # "internship" marks an internship; blank = decided from the title
        f'role_category: {json.dumps(job.get("role_category", ""))}',
        f'qualification: {json.dumps(job.get("qualification") or UNKNOWN_QUALIFICATION, ensure_ascii=False)}',
        f'experience: {json.dumps(job.get("experience", "Not mentioned by the employer"))}',
        f'gender_restriction: {json.dumps(job.get("gender_restriction", "none"))}',
        "",
        f'salary_text: {json.dumps(job.get("salary_text", ""))}',
        f'salary_estimated: {str(bool(job.get("salary_estimated", False))).lower()}',
        "",
        f'apply_url: {json.dumps(job.get("apply_url", ""))}',
        f'source_name: {json.dumps(job.get("source_name", ""))}',
        f'source_url: {json.dumps(job.get("source_url", ""))}',
        f'job_id: {json.dumps(job.get("job_id", make_job_id(job["company"], job.get("role_category",""), job.get("location",""))))}',
        "",
        f'posted_date: {json.dumps(post_date)}',
        f'last_date: {json.dumps(job.get("last_date", ""))}',
        f'verified_date: {json.dumps(post_date)}',
        'status: "open"',
        "",
        f'summary: {json.dumps(job.get("summary", ""))}',
        f'tags: {json.dumps(tags)}',
        f'locations: {json.dumps(loc_tags)}',
        f'roles: {json.dumps(roles)}',
        f'is_mnc: {str(bool(job.get("is_mnc", False))).lower()}',
        "aliases: []",
        "---",
        "",
        job.get("summary", ""),
        "",
        f'**Company:** {job["company"]}',
        f'**Location:** {job.get("location", "")}',
        f'**Role:** {job.get("role_category", "")}',
        f'**Qualification:** {job.get("qualification") or UNKNOWN_QUALIFICATION}',
        f'**Experience:** {job.get("experience", "Not mentioned by the employer")}',
        f'**Salary:** {job.get("salary_text") or "Not mentioned by the employer"}',
    ]
    return "\n".join(lines) + "\n"


def import_file(path: str, report: list) -> int:
    with open(path, encoding="utf-8") as f:
        jobs = json.load(f)
    if not isinstance(jobs, list):
        jobs = [jobs]

    written = 0
    for job in jobs:
        # Validate required fields
        if not job.get("company") or job["company"].lower().strip() in GENERIC_COMPANIES:
            report.append(f"SKIP (generic company): {job.get('title', '?')} — {job.get('company', '?')}")
            continue
        if not job.get("title"):
            report.append(f"SKIP (no title): {job}")
            continue

        job["title"] = clean_title(job["title"], job["company"])
        job["title"] = _VALIDATE_TAIL_RE.sub("", job["title"]).strip(" -|–")
        if not job["title"]:
            report.append(f"SKIP (title empty after cleaning): {job.get('company', '?')}")
            continue
        missing = [f for f in REQUIRED_TO_IMPORT if not str(job.get(f) or "").strip()]
        if missing:
            # Skipping one bad record is better than failing the whole day's build.
            report.append(f"SKIP (missing {', '.join(missing)}): {job['title']} — {job['company']}")
            continue
        post_date = job.get("posted_date") or date.today().isoformat()
        slug = str(job.get("slug") or "").strip()
        if not _SLUG_OK.match(slug):
            slug = make_slug(job, post_date)
        dest = os.path.join(CONTENT_DIR, f"{slug}.md")

        if os.path.exists(dest):
            report.append(f"EXISTS (skipped): {slug}")
            continue

        os.makedirs(CONTENT_DIR, exist_ok=True)
        with open(dest, "w", encoding="utf-8") as fout:
            fout.write(render_frontmatter(job, slug, post_date))
        report.append(f"WRITTEN: {slug}")
        written += 1
    return written


def main():
    ap = argparse.ArgumentParser(description="Import jobs from JSON inbox into content/jobs/")
    ap.add_argument("files", nargs="+", help="JSON inbox file(s)")
    args = ap.parse_args()

    report = []
    total = 0
    for f in args.files:
        total += import_file(f, report)
        # Move processed file so it isn't re-imported
        done_dir = os.path.join(os.path.dirname(f), "done")
        os.makedirs(done_dir, exist_ok=True)
        os.rename(f, os.path.join(done_dir, os.path.basename(f)))

    print(f"\n=== Import report: {total} new jobs written ===")
    for line in report:
        print(f"  {line}")


if __name__ == "__main__":
    main()
