---
title: ""
date: {{ .Date }}
draft: false

# ── Employer ───────────────────────────────────────────────────────────────
company: ""          # Real employer name. Never "via LinkedIn/Naukri".
location: ""         # Full display string, e.g. "Technopark, Thiruvananthapuram, Kerala"
location_city: ""    # e.g. "Thiruvananthapuram"
location_state: ""   # e.g. "Kerala"
area: ""             # Technopark | Infopark | Cyberpark | SmartCity | Remote | Other

# ── Role ───────────────────────────────────────────────────────────────────
category: "it"       # it | non-it
role_category: ""    # IT Support | Software Dev | Cloud | QA/Testing | System Admin | BPO/Voice | Non-IT | Other IT
qualification: ""    # e.g. "B.Tech / BCA / BSc CS" — from source; "Not mentioned by the employer" if absent
experience: ""       # e.g. "0–1 year" — from source; "Freshers / 0 experience" or "Not mentioned by the employer"
gender_restriction: "none"   # none | male | female

# ── Compensation ───────────────────────────────────────────────────────────
salary_text: ""      # Exact text from the posting, or ""
salary_estimated: false  # true only when salary was inferred/estimated, not stated

# ── Links & IDs ────────────────────────────────────────────────────────────
apply_url: ""
source_name: ""      # e.g. "technopark.in" | "naukri.com" | "linkedin.com"
source_url: ""       # original source listing URL
job_id: ""           # hash of company + normalised_role + location (set by import script)

# ── Dates & Status ─────────────────────────────────────────────────────────
posted_date: {{ .Date.Format "2006-01-02" }}
last_date: ""        # "YYYY-MM-DD" or "" if not stated
verified_date: {{ .Date.Format "2006-01-02" }}
status: "open"       # open | closed

# ── Hugo taxonomies ────────────────────────────────────────────────────────
summary: ""
tags: []
locations: []
roles: []
is_mnc: false
aliases: []
---
