#!/usr/bin/env python3
"""Checks for scripts/qualification.py and scripts/fill_qualification.py. No network: pages are small invented strings."""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fill_qualification as fq  # noqa: E402
from qualification import infopark_job_text, listing_text, qualification_from_text as q  # noqa: E402

failures: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        failures.append(what)


# --- the reader ---
check(q("Requirements: Bachelor's degree in any discipline. MS Office basics.") == "Any Degree", "any discipline")
check(q("Qualification: B.Tech/BE in CS, or BCA / MCA.") == "B.Tech / BE / BCA / MCA", "several degrees in one label")
check(q("Any graduate can apply. Good communication.") == "Any Degree", "any graduate")
check(q("MBA preferred for the role") == "MBA", "single degree")
check(q("Diploma in electronics or B.Sc Electronics") == "B.Sc / Diploma", "order is fixed, diploma counted")
check(q("You should be in the office five days a week and be able to travel") == "", "'be' is not the BE degree")
check(q("Strong Linux and networking skills, 6 months of internship") == "", "no degree words, no label")
check(q("Bachelor's degree required") == "Bachelor's degree", "bachelor's degree without a field")
check(q("") == "" and q(None) == "", "empty text gives no label")

tp = ('<html><body><div id="app" data-page="' +
      json.dumps({"props": {"jobListing": {"job_description_content": "<ul><li>Bachelor&#039;s degree in any discipline</li></ul>",
                                            "preferred_skills_content": "<p>Communication</p>"}}}).replace('"', "&quot;") +
      '"></div></body></html>')
check(listing_text(tp).startswith("Bachelor's degree in any discipline"), "Technopark data-page text is read")
check(q(listing_text(tp)) == "Any Degree", "Technopark page gives Any Degree")
check(listing_text("<html><p>Whole page text with MBA in a menu</p></html>") == "", "no data-page means no text: the whole page is never used")

NOISE = '<div class="modal-body"><label class="form-check-label">B-Tech graduates or MBA in Marketing</label></div>'
GOOD = ('<html><body>' + NOISE + '<div class="border-box apply-box"><div class="job-description"><p><strong>Education</strong></p>'
        '<p>UG: Any Graduate</p><ul><li>Linux basics</li></ul></div>'
        '<div class="job-description d-none">&lt;p&gt;hidden copy: MBA&lt;/p&gt;</div></div></body></html>')
check(infopark_job_text(GOOD) == "Education UG: Any Graduate Linux basics", f"Infopark: only the visible description is read: {infopark_job_text(GOOD)!r}")
check(q(infopark_job_text(GOOD)) == "Any Degree", "Infopark page gives Any Degree, not the MBA from the menu")
check(infopark_job_text("<html>" + NOISE + "</html>") == "", "Infopark page with no description block reads as nothing")
TWO = GOOD.replace("</body>", '<div class="job-description"><p>Another job needs an MBA</p></div></body>')
check(infopark_job_text(TWO) == "", "two visible descriptions: cannot tell which is this job's, so nothing")

# --- the fill step ---
TODAY = dt.date(2026, 12, 17)
LONG = " ".join(["Responsibilities include handling customer queries and documentation."] * 6)


def page(slug: str, qual: str, posted: str, url: str) -> str:
    return (f'---\ntitle: "{slug}"\nqualification: "{qual}"\nexperience: "Fresher"\nposted_date: "{posted}"\n'
            f'source_url: "{url}"\napply_url: "{url}"\n---\n\n**Qualification:** {qual}\n**Experience:** Fresher\n')


def run(pages: dict[str, str], fetch, **kw):
    folder = Path(tempfile.mkdtemp())
    for name, text in pages.items():
        (folder / name).write_text(text, encoding="utf-8")
    report = fq.fill(folder, TODAY, fetch=fetch, pause=0, **kw)
    return folder, report


NS, UK = fq.NOT_STATED, fq.UNKNOWN
pages = {
    "a-found.md": page("a", NS, "2026-12-17", "https://technopark.in/job-details/1?job=A"),
    "b-none.md": page("b", NS, "2026-12-16", "https://technopark.in/job-details/7?job=B"),
    "g-infopark.md": page("g", NS, "2026-12-17", "https://infopark.in/jobs/co/g"),
    "h-infopark-ok.md": page("h", UK, "2026-12-17", "https://infopark.in/jobs/co/h"),
    "i-infopark-two.md": page("i", UK, "2026-12-17", "https://infopark.in/jobs/co/i"),
    "c-news.md": page("c", NS, "2026-12-17", "https://news.google.com/articles/xyz"),
    "d-old.md": page("d", NS, "2026-12-10", "https://technopark.in/job-details/4?job=D"),
    "e-real.md": page("e", "B.Tech / BCA", "2026-12-17", "https://technopark.in/job-details/5?job=E"),
    "f-broken.md": page("f", UK, "2026-12-17", "https://technopark.in/job-details/6?job=F"),
}
def tp(text: str) -> str:  # a Technopark page: description inside the data-page JSON
    data = json.dumps({"props": {"jobListing": {"job_description_content": "<p>" + text + "</p>"}}})
    return '<div id="app" data-page="' + data.replace('"', "&quot;") + '"></div>'


html = {"/1": tp(LONG + " Requirements: B.Tech or BCA or MCA graduates."), "/4": tp(LONG + " MBA"), "/7": tp(LONG),
        "/g": NOISE + "<p>" + LONG + " MBA</p>",  # Infopark page without a description block: not readable
        "/h": GOOD.replace("Linux basics", "Linux basics. " + LONG), "/i": TWO}


def fetch(url):
    if url.endswith("/6?job=F"):
        raise OSError("boom")
    for key, val in html.items():
        if url.rstrip("/").endswith(key) or ("/job-details" + key) in url:
            return val
    return "<p>too short</p>"


folder, rep = run(pages, fetch)
text = lambda n: (folder / n).read_text(encoding="utf-8")  # noqa: E731
check('qualification: "B.Tech / BE / BCA / MCA"' in text("a-found.md") and "**Qualification:** B.Tech / BE / BCA / MCA" in text("a-found.md"),
      "a degree found on the page is written to the front matter and the body")
check(f'qualification: "{NS}"' in text("b-none.md"), "page read, no degree stated: stays 'not mentioned'")
check(f'qualification: "{UK}"' in text("c-news.md") and f"**Qualification:** {UK}" in text("c-news.md"),
      "a page we cannot read becomes 'check the posting', not a claim about the employer")
check(f'qualification: "{NS}"' in text("d-old.md"), "pages older than the window are never touched")
check('qualification: "B.Tech / BCA"' in text("e-real.md"), "a real qualification is never overwritten")
check(f'qualification: "{UK}"' in text("g-infopark.md"), "an Infopark page with no description block stays 'check the posting', never a guess from the menus")
check('qualification: "Any Degree"' in text("h-infopark-ok.md"), "an Infopark job's own Education section is read")
check(f'qualification: "{UK}"' in text("i-infopark-two.md"), "an Infopark page with two visible descriptions is not guessed from")
check(f'qualification: "{UK}"' in text("f-broken.md"), "a fetch error leaves the page unchanged and does not raise")
check(rep["filled"] == 2 and rep["fetches"] == 6, f"report counts are right: {rep}")

# idempotent, and the fetch limit leaves the rest for the next run
_, rep2 = run(pages, fetch, max_fetches=1)
check(rep2["fetches"] == 1 and rep2["skipped"] >= 1, f"fetch limit is respected: {rep2}")

if failures:
    print("FAILED:\n - " + "\n - ".join(failures))
    sys.exit(1)
print("qualification tests passed")
