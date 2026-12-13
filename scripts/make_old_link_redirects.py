#!/usr/bin/env python3
"""scripts/make_old_link_redirects.py: make the old-style job links open the job page.

Job messages that were posted to Telegram link to  <site>/<date>-<job-name>/  (no /jobs/ in the path). The pages live at
<site>/jobs/<date>-<job-name>/, so those links ended in 404. For every built job page this writes a tiny redirect page at
the old path. Run it right after `hugo`, on the built folder:

    python scripts/make_old_link_redirects.py docs/

Safe to run again: it never overwrites a real page, only its own redirect pages.
"""
import re
import sys
from pathlib import Path

BASE = "https://uarehired.muhammedajas.com"
MARK = "<!-- old-link-redirect -->"
STEM = re.compile(r"^\d{4}-\d{2}-\d{2}-.+")

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
{mark}
<title>Redirecting to the job page</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
</head><body><p>This job page is here: <a href="{url}">{url}</a></p></body></html>
"""


def main(argv) -> int:
    out = Path(argv[1] if len(argv) > 1 else "docs")
    jobs = out / "jobs"
    if not jobs.is_dir():
        print(f"make_old_link_redirects: no {jobs}; nothing to do")
        return 0
    made = kept = 0
    for page in sorted(p for p in jobs.iterdir() if p.is_dir() and STEM.match(p.name) and (p / "index.html").exists()):
        dest = out / page.name / "index.html"
        if dest.exists() and MARK not in dest.read_text(encoding="utf-8", errors="replace"):
            kept += 1  # a real page is already there
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(PAGE.format(mark=MARK, url=f"{BASE}/jobs/{page.name}/"), encoding="utf-8")
        made += 1
    print(f"make_old_link_redirects: {made} redirect page(s) written, {kept} left alone")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
