"""
HireMatch Job Scraper
Wraps python-jobspy to scrape Indeed + Naukri.
WHY Indeed as primary: no rate limiting, full JD text returned.
WHY Naukri as India-primary: returns structured skills data,
perfect for matching. Zero other tools optimize for this.
WHY avoid LinkedIn as default: rate limits at page 10,
kills live demos. Made optional with a warning.
"""

import pandas as pd
from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class JobResult:
    title: str
    company: str
    location: str
    description: str
    salary: str
    remote: bool
    date_posted: str
    job_url: str
    site: str
    skills_required: list


def scrape_jobs(
    keyword: str,
    location: str = "Bangalore, India",
    sites: list = None,
    results_per_site: int = 10,
) -> list[JobResult]:
    """
    Scrape jobs from specified sites.
    Returns list of JobResult objects.
    """
    if sites is None:
        sites = ["indeed", "naukri"]

    # Cap at 20 per site for demo safety — avoids rate limits
    results_per_site = min(results_per_site, 20)

    try:
        from jobspy import scrape_jobs as jobspy_scrape

        df = jobspy_scrape(
            site_name=sites,
            search_term=keyword,
            location=location,
            results_wanted=results_per_site,
            hours_old=72,           # Jobs posted in last 3 days
            country_indeed="india", # India-first
        )

        if df is None or df.empty:
            logger.warning("No jobs found.")
            return []

        jobs = []
        for _, row in df.iterrows():
            # Extract skills from description if available
            skills = []
            if pd.notna(row.get('job_skills', '')):
                raw_skills = str(row.get('job_skills', ''))
                skills = [s.strip() for s in raw_skills.split(',') if s.strip()]

            # Clean description
            description = str(row.get('description', '')) or ""
            description = description[:3000]  # Cap for LLM context

            # Format salary
            salary = ""
            min_sal = row.get('min_amount', None)
            max_sal = row.get('max_amount', None)
            currency = row.get('currency', 'INR')
            if pd.notna(min_sal) and pd.notna(max_sal):
                salary = f"{currency} {int(min_sal):,} - {int(max_sal):,}"
            elif pd.notna(min_sal):
                salary = f"{currency} {int(min_sal):,}+"

            jobs.append(JobResult(
                title=str(row.get('title', '')),
                company=str(row.get('company', '')),
                location=str(row.get('location', '')),
                description=description,
                salary=salary,
                remote=bool(row.get('is_remote', False)),
                date_posted=str(row.get('date_posted', '')),
                job_url=str(row.get('job_url', '')),
                site=str(row.get('site', '')),
                skills_required=skills,
            ))

        logger.info(f"Scraped {len(jobs)} jobs for '{keyword}' in '{location}'")
        return jobs

    except ImportError:
        logger.error("python-jobspy not installed. Run: pip install python-jobspy")
        return []
    except Exception as e:
        logger.error(f"Scraping error: {e}")
        return []


def jobs_to_dataframe(jobs: list[JobResult]) -> pd.DataFrame:
    """Convert job results to a DataFrame for display."""
    if not jobs:
        return pd.DataFrame()
    return pd.DataFrame([{
        "Title": j.title,
        "Company": j.company,
        "Location": j.location,
        "Salary": j.salary or "Not listed",
        "Remote": "Yes" if j.remote else "No",
        "Posted": j.date_posted,
        "Site": j.site,
        "URL": j.job_url,
    } for j in jobs])
