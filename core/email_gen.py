"""
HireMatch Email Generator
Evidence-based cold emails — not templates.
WHY evidence-based: 78% of hiring managers look for personalized details.
Generic "I am a great fit" emails get ignored. Emails that reference
specific JD requirements matched against your actual experience get replies.
"""

import os
from core.resume_parser import ResumeProfile
from core.job_scraper import JobResult
from core.matcher import ATSResult


SYSTEM_PROMPT = """You are an expert career coach who writes highly personalized,
evidence-based cold emails for job applications.

Rules:
- Never use generic phrases like "I am a great fit" or "I believe I would excel"
- Always reference specific requirements from the JD and match them to specific experience
- Keep it under 150 words — hiring managers read emails in 10 seconds
- Professional but human tone — not robotic
- End with a clear, single call to action
- Never mention AI wrote this email
- Subject line must be specific, not generic"""


def build_evidence_prompt(profile: ResumeProfile, job: JobResult, ats: ATSResult) -> str:
    """Build a prompt with specific evidence from resume and JD."""

    # Pick top 3 matched skills as evidence
    evidence_skills = ats.skills_matched[:3]

    # Build evidence string
    evidence = ""
    if evidence_skills:
        evidence = f"Matched skills to highlight: {', '.join(evidence_skills)}"

    # Candidate name
    name = profile.contact.name or "the candidate"
    email_addr = profile.contact.email or ""
    phone = profile.contact.phone or ""
    linkedin = profile.contact.linkedin or ""
    exp_years = profile.total_years_experience

    prompt = f"""Write a cold job application email for the following:

CANDIDATE:
- Name: {name}
- Years of experience: {exp_years}
- Top skills: {', '.join(profile.skills[:8])}
- {evidence}

JOB:
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Key requirements from JD: {', '.join(ats.jd_keywords[:8])}

MATCH CONTEXT:
- Overall fit score: {ats.overall_score}%
- Matched skills: {', '.join(ats.skills_matched[:5])}
- Missing skills: {', '.join(ats.skills_missing[:3])}

CONTACT TO INCLUDE AT BOTTOM:
{email_addr} | {phone} | {linkedin}

Write:
1. Subject line (specific, not generic)
2. Email body (under 150 words, evidence-based, professional but human)

Format:
SUBJECT: [subject line here]

[email body here]"""

    return prompt


def generate_email(
    profile: ResumeProfile,
    job: JobResult,
    ats: ATSResult,
    api_key: str,
    provider: str = "gemini",
) -> str:
    """
    Generate a personalized cold email.
    Returns formatted string with subject + body.
    """
    prompt = build_evidence_prompt(profile, job, ats)

    try:
        if provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            response = model.generate_content(f"{SYSTEM_PROMPT}\n\n{prompt}")
            return response.text.strip()

        elif provider == "openai":
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=500,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()

    except Exception as e:
        return f"Email generation failed: {e}"

    return "No provider configured."


def generate_bulk_emails(
    profile: ResumeProfile,
    ranked_jobs: list[tuple[JobResult, ATSResult]],
    api_key: str,
    provider: str = "gemini",
    top_n: int = 5,
) -> list[dict]:
    """
    Generate emails for top N matched jobs.
    Returns list of dicts with job info + email content.
    """
    results = []
    # Only generate for jobs with score >= 40 — no point emailing weak matches
    strong_matches = [(job, ats) for job, ats in ranked_jobs if ats.overall_score >= 40][:top_n]

    for job, ats in strong_matches:
        email_content = generate_email(profile, job, ats, api_key, provider)
        results.append({
            "job_title": job.title,
            "company": job.company,
            "score": ats.overall_score,
            "email": email_content,
            "job_url": job.job_url,
        })

    return results
