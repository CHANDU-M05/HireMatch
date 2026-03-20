# HireMatch — AI Job Application Pipeline

An end-to-end AI-powered job application tool. Upload your resume, scrape live jobs, get transparent ATS match scores, and generate personalized cold emails — all in one pipeline.

![Python](https://img.shields.io/badge/Python-3.12+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red)

---

## The problem it solves

Every job tool makes you find the job yourself, paste the JD manually, and write your own email. HireMatch connects job discovery → ATS scoring → personalized email in one flow. Thats 45 minutes of manual work per application, eliminated.

---

## Features

- **Resume parser** — PDF → structured profile (skills, experience, education, contact)
- **Live job scraper** — Indeed + Naukri via JobSpy, India-first
- **Transparent ATS scoring** — keyword match breakdown, not a black box number
- **Skill gap analysis** — exactly which keywords are missing and why
- **Evidence-based cold emails** — references specific JD requirements matched to your experience
- **Bulk email export** — download all emails as ZIP, review and send manually

---

## Why transparent scoring matters

In 2026, the Colorado AI Act requires AI hiring tools to be explainable. A black box fit score is legally risky and useless to the applicant. HireMatch shows exactly which keywords matched, which are missing, and what to fix — not just a number.

---

## Project structure
```
HireMatch/
├── app.py                  # Streamlit UI — 4 tabs
├── core/
│   ├── resume_parser.py    # PDF → structured ResumeProfile
│   ├── job_scraper.py      # JobSpy wrapper — Indeed + Naukri
│   ├── matcher.py          # ATS keyword breakdown + fit score
│   └── email_gen.py        # Evidence-based cold email generator
├── requirements.txt
└── .env.example
```

---

## Setup
```bash
git clone https://github.com/CHANDU-M05/HireMatch
cd HireMatch
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add GEMINI_API_KEY or OPENAI_API_KEY to .env
streamlit run app.py
```

---

## How it works

1. **Resume tab** — upload PDF, see parsed skills and experience
2. **Jobs tab** — search by keyword + location, scrape live results
3. **Match tab** — ATS score breakdown per job, skill gap, improvement tips
4. **Emails tab** — generate personalized cold emails, download as ZIP

---

## Engineering decisions

**Why JobSpy over custom scraper?**
JobSpy handles Indeed, Naukri, LinkedIn, Glassdoor with one API call. Building custom scrapers for each site is a maintenance nightmare. JobSpy is actively maintained and handles rate limits gracefully.

**Why India-first?**
Naukri returns structured skills data per job — perfect for matching. Zero other open-source tools optimize for Indian job seekers. Bangalore/Mumbai/Delhi location awareness built in.

**Why not auto-apply?**
Research shows mass auto-apply reduces response rates by 39%. HireMatch generates emails for human review and manual sending — quality over quantity.

**Why evidence-based emails?**
78% of hiring managers look for personalized details. Generic "I am a great fit" emails get ignored. HireMatch pulls specific matches between your resume and the JD to build emails that get replies.

---

## Built by

Chandu — [GitHub](https://github.com/CHANDU-M05)
