"""
HireMatch Matcher
ATS keyword breakdown + fit score with full transparency.
WHY transparency: black box scores are legally risky in 2026
(Colorado AI Act). Every score shows its work.
"""

import re
from pydantic import BaseModel
from core.resume_parser import ResumeProfile, KNOWN_SKILLS
from core.job_scraper import JobResult


class SkillMatch(BaseModel):
    skill: str
    in_resume: bool
    in_jd: bool


class ATSResult(BaseModel):
    overall_score: int                  # 0-100
    keyword_score: int                  # % of JD keywords found in resume
    experience_score: int               # experience level match
    skills_matched: list[str] = []      # green — found in both
    skills_missing: list[str] = []      # red — in JD, not in resume
    skills_extra: list[str] = []        # bonus — in resume, not required
    jd_keywords: list[str] = []         # all keywords extracted from JD
    experience_required: float = 0.0
    experience_candidate: float = 0.0
    experience_flag: bool = False       # True if under-qualified
    remote_match: bool = False
    verdict: str = ""                   # one-line human readable verdict
    improvement_tips: list[str] = []    # actionable fixes


def extract_jd_keywords(jd_text: str) -> list[str]:
    """
    Extract technical keywords from job description.
    Same approach as resume — match against known skills database
    for deterministic, ATS-accurate results.
    """
    text_lower = jd_text.lower()
    found = []
    for skill in KNOWN_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found.append(skill)
    return sorted(found)


def extract_required_experience(jd_text: str) -> float:
    """Extract years of experience required from JD."""
    patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'(\d+)\+?\s*years?\s*experience',
        r'minimum\s*(\d+)\s*years?',
        r'at\s*least\s*(\d+)\s*years?',
        r'(\d+)-\d+\s*years?',
    ]
    for pattern in patterns:
        match = re.search(pattern, jd_text.lower())
        if match:
            return float(match.group(1))
    return 0.0


def score_match(profile: ResumeProfile, job: JobResult) -> ATSResult:
    """
    Score resume against job description.
    Returns fully transparent ATSResult — every score shows its work.
    """
    jd_text = job.description
    jd_keywords = extract_jd_keywords(jd_text)

    resume_skills_lower = [s.lower() for s in profile.skills]

    # Keyword matching
    matched = [k for k in jd_keywords if k in resume_skills_lower]
    missing = [k for k in jd_keywords if k not in resume_skills_lower]
    extra = [s for s in resume_skills_lower if s not in jd_keywords]

    # Keyword score
    keyword_score = int((len(matched) / len(jd_keywords) * 100)) if jd_keywords else 50

    # Experience score
    required_exp = extract_required_experience(jd_text)
    candidate_exp = profile.total_years_experience
    experience_flag = False

    if required_exp == 0:
        experience_score = 100
    elif candidate_exp >= required_exp:
        experience_score = 100
    elif candidate_exp >= required_exp * 0.75:
        experience_score = 75
        experience_flag = True
    elif candidate_exp >= required_exp * 0.5:
        experience_score = 50
        experience_flag = True
    else:
        experience_score = 25
        experience_flag = True

    # Remote match
    remote_match = job.remote

    # Overall score — weighted average
    # WHY these weights: keywords are what ATS actually scans (60%),
    # experience is the next filter (40%)
    overall_score = int(keyword_score * 0.6 + experience_score * 0.4)

    # Verdict
    if overall_score >= 80:
        verdict = "Strong match — apply immediately"
    elif overall_score >= 60:
        verdict = "Good match — minor gaps to address"
    elif overall_score >= 40:
        verdict = "Partial match — significant gaps"
    else:
        verdict = "Weak match — major upskilling needed"

    # Improvement tips — actionable, specific
    tips = []
    if missing:
        top_missing = missing[:5]
        tips.append(f"Add these keywords to your resume: {', '.join(top_missing)}")
    if experience_flag:
        tips.append(
            f"JD requires {required_exp:.0f} years, you have {candidate_exp:.0f}. "
            f"Highlight project complexity to compensate."
        )
    if keyword_score < 50:
        tips.append("Less than 50% keyword match — tailor your resume summary to mirror JD language.")
    if not profile.summary:
        tips.append("Add a summary section — ATS systems weight summaries heavily.")

    return ATSResult(
        overall_score=overall_score,
        keyword_score=keyword_score,
        experience_score=experience_score,
        skills_matched=matched,
        skills_missing=missing,
        skills_extra=extra[:10],
        jd_keywords=jd_keywords,
        experience_required=required_exp,
        experience_candidate=candidate_exp,
        experience_flag=experience_flag,
        remote_match=remote_match,
        verdict=verdict,
        improvement_tips=tips,
    )


def rank_jobs(profile: ResumeProfile, jobs: list[JobResult]) -> list[tuple[JobResult, ATSResult]]:
    """Score and rank all jobs by match score."""
    results = []
    for job in jobs:
        ats = score_match(profile, job)
        results.append((job, ats))
    results.sort(key=lambda x: x[1].overall_score, reverse=True)
    return results
