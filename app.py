"""
HireMatch — AI-Powered Job Application Pipeline
Resume parsing → Live job scraping → ATS matching → Cold email generation
"""

import os
import zipfile
import io
from pathlib import Path
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from core.resume_parser import parse_resume
from core.job_scraper import scrape_jobs, jobs_to_dataframe
from core.matcher import score_match, rank_jobs
from core.email_gen import generate_email, generate_bulk_emails

load_dotenv()

st.set_page_config(
    page_title="HireMatch — AI Job Pipeline",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ──
with st.sidebar:
    st.markdown("## HireMatch")
    st.caption("Resume → Jobs → Match → Email")

    provider = st.selectbox("AI Provider", ["gemini", "openai"])

    if provider == "gemini":
        api_key = st.text_input("Gemini API Key", type="password",
                                value=os.getenv("GEMINI_API_KEY", ""))
    else:
        api_key = st.text_input("OpenAI API Key", type="password",
                                value=os.getenv("OPENAI_API_KEY", ""))

    st.markdown("---")
    st.caption("Built by Chandu | github.com/CHANDU-M05")

# ── Session state ──
for key in ["profile", "jobs", "ranked_jobs", "emails"]:
    if key not in st.session_state:
        st.session_state[key] = None

# ── Tabs ──
tab1, tab2, tab3, tab4 = st.tabs(["Resume", "Jobs", "Match", "Emails"])


# ════════════════════════════════════════
# TAB 1 — RESUME
# ════════════════════════════════════════
with tab1:
    st.markdown("### Upload your resume")
    st.caption("PDF only. Your data never leaves your machine.")

    uploaded = st.file_uploader("Upload Resume PDF", type=["pdf"])

    if uploaded:
        with st.spinner("Parsing resume..."):
            profile = parse_resume(uploaded.read())
            st.session_state.profile = profile

        st.success("Resume parsed successfully.")

        # Contact info
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Contact")
            c = profile.contact
            if c.name: st.markdown(f"**Name:** {c.name}")
            if c.email: st.markdown(f"**Email:** {c.email}")
            if c.phone: st.markdown(f"**Phone:** {c.phone}")
            if c.location: st.markdown(f"**Location:** {c.location}")
            if c.linkedin: st.markdown(f"**LinkedIn:** {c.linkedin}")
            if c.github: st.markdown(f"**GitHub:** {c.github}")

        with col2:
            st.markdown("#### Experience")
            st.metric("Total years", f"{profile.total_years_experience:.1f}")
            if profile.summary:
                st.markdown("**Summary:**")
                st.caption(profile.summary[:300])

        st.markdown("#### Skills detected")
        if profile.skills:
            # Render skills as colored chips
            chips = " ".join([f"`{s}`" for s in profile.skills])
            st.markdown(chips)
        else:
            st.warning("No skills detected. Make sure your resume lists skills clearly.")

        with st.expander("Raw extracted text"):
            st.text(profile.raw_text[:2000])


# ════════════════════════════════════════
# TAB 2 — JOBS
# ════════════════════════════════════════
with tab2:
    st.markdown("### Search live jobs")

    col1, col2, col3 = st.columns(3)
    with col1:
        keyword = st.text_input("Job title / keyword", placeholder="Python Developer")
    with col2:
        location = st.selectbox("Location", [
            "Bangalore, India", "Mumbai, India", "Delhi, India",
            "Hyderabad, India", "Chennai, India", "Pune, India",
            "Remote", "United States", "United Kingdom"
        ])
    with col3:
        sites = st.multiselect("Job sites", ["indeed", "naukri", "linkedin"],
                               default=["indeed", "naukri"],
                               help="LinkedIn may rate-limit. Use Indeed + Naukri for reliable results.")

    results_count = st.slider("Results per site", 5, 20, 10)

    if sites and "linkedin" in sites:
        st.warning("LinkedIn rate-limits at ~10 results. Results may be incomplete.")

    if st.button("Search jobs", type="primary"):
        if not keyword:
            st.error("Enter a job keyword.")
            st.stop()
        if not sites:
            st.error("Select at least one job site.")
            st.stop()

        with st.spinner(f"Scraping {', '.join(sites)} for '{keyword}' in {location}..."):
            jobs = scrape_jobs(
                keyword=keyword,
                location=location,
                sites=sites,
                results_per_site=results_count,
            )
            st.session_state.jobs = jobs

        if not jobs:
            st.error("No jobs found. Try a different keyword or location.")
        else:
            st.success(f"Found {len(jobs)} jobs.")
            df = jobs_to_dataframe(jobs)
            st.dataframe(df, use_container_width=True)

    elif st.session_state.jobs:
        st.info(f"{len(st.session_state.jobs)} jobs loaded from last search.")
        df = jobs_to_dataframe(st.session_state.jobs)
        st.dataframe(df, use_container_width=True)


# ════════════════════════════════════════
# TAB 3 — MATCH
# ════════════════════════════════════════
with tab3:
    st.markdown("### ATS match analysis")

    if not st.session_state.profile:
        st.warning("Upload your resume in the Resume tab first.")
        st.stop()

    if not st.session_state.jobs:
        st.warning("Search for jobs in the Jobs tab first.")
        st.stop()

    if st.button("Run match analysis", type="primary"):
        with st.spinner("Scoring all jobs against your resume..."):
            ranked = rank_jobs(st.session_state.profile, st.session_state.jobs)
            st.session_state.ranked_jobs = ranked

    if st.session_state.ranked_jobs:
        ranked = st.session_state.ranked_jobs
        st.success(f"Analyzed {len(ranked)} jobs. Ranked by ATS score.")

        for i, (job, ats) in enumerate(ranked):
            # Score color
            if ats.overall_score >= 80:
                color = "🟢"
            elif ats.overall_score >= 60:
                color = "🟡"
            elif ats.overall_score >= 40:
                color = "🟠"
            else:
                color = "🔴"

            with st.expander(
                f"{color} {ats.overall_score}% — {job.title} at {job.company} ({job.location})"
            ):
                col1, col2, col3 = st.columns(3)
                col1.metric("Overall score", f"{ats.overall_score}%")
                col2.metric("Keyword match", f"{ats.keyword_score}%")
                col3.metric("Experience match", f"{ats.experience_score}%")

                st.markdown(f"**Verdict:** {ats.verdict}")

                if ats.experience_flag:
                    st.warning(
                        f"Experience gap: JD requires {ats.experience_required:.0f} years, "
                        f"you have {ats.experience_candidate:.0f} years."
                    )

                col_a, col_b = st.columns(2)
                with col_a:
                    if ats.skills_matched:
                        st.markdown("**Matched skills (green)**")
                        st.success(" · ".join(ats.skills_matched))
                with col_b:
                    if ats.skills_missing:
                        st.markdown("**Missing skills (red)**")
                        st.error(" · ".join(ats.skills_missing))

                if ats.improvement_tips:
                    st.markdown("**How to improve your match:**")
                    for tip in ats.improvement_tips:
                        st.markdown(f"- {tip}")

                if job.job_url and job.job_url != "nan":
                    st.link_button("View job posting", job.job_url)


# ════════════════════════════════════════
# TAB 4 — EMAILS
# ════════════════════════════════════════
with tab4:
    st.markdown("### Generate cold emails")
    st.caption(
        "Evidence-based emails — each one references specific JD requirements "
        "matched to your actual experience. Not templates."
    )

    if not st.session_state.profile:
        st.warning("Upload your resume in the Resume tab first.")
        st.stop()

    if not st.session_state.ranked_jobs:
        st.warning("Run match analysis in the Match tab first.")
        st.stop()

    if not api_key:
        st.error("Add your API key in the sidebar.")
        st.stop()

    top_n = st.slider("Generate emails for top N matches", 1, 10, 5)

    if st.button("Generate emails", type="primary"):
        ranked = st.session_state.ranked_jobs
        strong = [(j, a) for j, a in ranked if a.overall_score >= 40][:top_n]

        if not strong:
            st.error("No jobs with score >= 40%. Improve your resume or search for different roles.")
            st.stop()

        with st.spinner(f"Generating {len(strong)} personalized emails..."):
            emails = generate_bulk_emails(
                profile=st.session_state.profile,
                ranked_jobs=ranked,
                api_key=api_key,
                provider=provider,
                top_n=top_n,
            )
            st.session_state.emails = emails

    if st.session_state.emails:
        emails = st.session_state.emails

        # Build ZIP for download
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            for i, e in enumerate(emails):
                filename = f"{i+1}_{e['company']}_{e['job_title']}.txt".replace(" ", "_")
                zf.writestr(filename, e["email"])
        zip_buffer.seek(0)

        st.download_button(
            "Download all emails (ZIP)",
            data=zip_buffer,
            file_name=f"hirematch_emails_{datetime.now().strftime('%Y%m%d')}.zip",
            mime="application/zip",
        )

        st.markdown("---")
        for e in emails:
            with st.expander(
                f"{e['score']}% — {e['job_title']} at {e['company']}"
            ):
                st.markdown(e["email"])
                st.caption(f"Job URL: {e['job_url']}")
                st.download_button(
                    "Download this email",
                    data=e["email"],
                    file_name=f"{e['company']}_{e['job_title']}.txt".replace(" ", "_"),
                    mime="text/plain",
                    key=f"dl_{e['company']}_{e['job_title']}",
                )
