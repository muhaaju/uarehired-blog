#!/usr/bin/env python3
"""Read the educational qualification out of a job posting's own text.

qualification_from_text(text) returns a short label such as "B.Tech / BE / BCA" or "Any Degree", or "" when
the text names no qualification. It never guesses: no degree words, no label.

listing_text(html) turns a Technopark or Infopark job page into plain text. Technopark pages are an Inertia
app: the description sits in a data-page JSON attribute, not in the visible HTML.
"""
from __future__ import annotations

import html as htmllib
import json
import re
from html.parser import HTMLParser

# (label, pattern). Matched case-insensitively unless the pattern turns that off for a part with (?-i:...).
_SPECIFIC = [
    ("B.Tech / BE", r"\bb\.?\s?tech\b|bachelor(?:'s|s)?\s+of\s+(?:engineering|technology)"
                    r"|(?-i:\bB\.?E\.?(?=\s*(?:[/,)&]|degree|graduate|in\s+(?:CS|IT|computer|electronics|engineering))))"),
    ("BCA", r"\bb\.?\s?c\.?\s?a\b|bachelor(?:'s|s)?\s+of\s+computer\s+applications?"),
    ("B.Sc", r"\bb\.?\s?sc\b|bachelor(?:'s|s)?\s+of\s+science"),
    ("B.Com", r"\bb\.?\s?com\b"),
    ("BBA", r"\bbba\b"),
    ("Diploma", r"\bdiploma\b"),
    ("M.Tech", r"\bm\.?\s?tech\b|master(?:'s|s)?\s+of\s+(?:engineering|technology)"),
    ("MCA", r"\bm\.?\s?c\.?\s?a\b|master(?:'s|s)?\s+of\s+computer\s+applications?"),
    ("M.Sc", r"\bm\.?\s?sc\b|master(?:'s|s)?\s+of\s+science"),
    ("MBA", r"\bmba\b|\bpgdm\b"),
]
_ANY = re.compile(r"\bany\s+(?:graduate|graduation|degree|discipline|stream|bachelor)"
                  r"|\bgraduate\s+in\s+any\b|bachelor(?:'s|s)?\s+degree\s+in\s+any\b", re.I)
_BACHELOR = re.compile(r"bachelor(?:'s|s)?\s+degree", re.I)
_DEGREE = re.compile(r"\bdegree\s+in\b|\bgraduate\s+in\b|\bgraduation\b|\bgraduates?\b", re.I)
_COMPILED = [(label, re.compile(pat, re.I)) for label, pat in _SPECIFIC]
MAX_LABELS = 5


def qualification_from_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "")
    found = [label for label, rx in _COMPILED if rx.search(text)]
    if found:
        return " / ".join(found[:MAX_LABELS])
    if _ANY.search(text):
        return "Any Degree"
    if _BACHELOR.search(text):
        return "Bachelor's degree"
    if _DEGREE.search(text):
        return "Degree"
    return ""


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        elif tag in ("br", "p", "li", "div", "h1", "h2", "h3", "h4", "tr"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _plain(fragment: str) -> str:
    p = _Text()
    p.feed(fragment or "")
    return re.sub(r"\s+", " ", "".join(p.parts)).strip()


def listing_text(page_html: str) -> str:
    """Plain text of a job page. Uses Technopark's data-page JSON when it is there, else the visible text."""
    m = re.search(r'data-page="([^"]*)"', page_html or "")
    if m:
        try:
            listing = json.loads(htmllib.unescape(m.group(1)))["props"]["jobListing"]
            body = " ".join(str(listing.get(k) or "") for k in ("job_description_content", "preferred_skills_content"))
            text = _plain(body)
            if text:
                return text
        except (ValueError, KeyError, TypeError):
            pass
    return _plain(page_html)
