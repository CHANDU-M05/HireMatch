"""
HireMatch Resume Parser
PDF → structured profile: skills, experience, education, contact.
WHY PyMuPDF: fastest PDF text extractor, handles scanned + digital PDFs,
no external dependencies, works offline.
"""

import re
from pathlib import Path
from pydantic import BaseModel
from typing import Optional
import fitz  # PyMuPDF


class ContactInfo(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""


class Experience(BaseModel):
    title: str = ""
    company: str = ""
    duration: str = ""
    description: str = ""


class Education(BaseModel):
    degree: str = ""
    institution: str = ""
    year: str = ""


class ResumeProfile(BaseModel):
    contact: ContactInfo = ContactInfo()
    summary: str = ""
    skills: list[str] = []
    experience: list[Experience] = []
    education: list[Education] = []
    raw_text: str = ""
    total_years_experience: float = 0.0


# ── Known skills database for extraction ──
KNOWN_SKILLS = {
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "swift", "kotlin", "ruby", "php", "scala", "r", "matlab",
    # Web
    "react", "angular", "vue", "nextjs", "nodejs", "fastapi", "django",
    "flask", "spring", "express", "html", "css", "tailwind",
    # Data / ML
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "spark",
    "kafka", "airflow", "mlflow", "huggingface", "langchain", "llm",
    "machine learning", "deep learning", "nlp", "computer vision",
    # Cloud / DevOps
    "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "jenkins",
    "github actions", "ci/cd", "linux", "bash",
    # Databases
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite",
    "cassandra", "dynamodb", "bigquery", "snowflake",
    # Tools
    "git", "jira", "confluence", "figma", "postman", "graphql", "rest api",
    "microservices", "agile", "scrum",
    # AI / LLM specific
    "openai", "gemini", "claude", "langchain", "rag", "vector database",
    "pinecone", "weaviate", "chroma", "prompt engineering",
}


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract raw text from PDF bytes."""
    text = ""
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()
    return text


def extract_contact(text: str) -> ContactInfo:
    """Extract contact information using regex patterns."""
    contact = ContactInfo()

    # Email
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if email_match:
        contact.email = email_match.group()

    # Phone — handles Indian (+91) and international formats
    phone_match = re.search(r'(\+91[\s\-]?)?[6-9]\d{9}|(\+\d{1,3}[\s\-]?)?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{4}', text)
    if phone_match:
        contact.phone = phone_match.group().strip()

    # LinkedIn
    linkedin_match = re.search(r'linkedin\.com/in/[\w\-]+', text, re.IGNORECASE)
    if linkedin_match:
        contact.linkedin = linkedin_match.group()

    # GitHub
    github_match = re.search(r'github\.com/[\w\-]+', text, re.IGNORECASE)
    if github_match:
        contact.github = github_match.group()

    # Name — first non-empty line that isn't an email/phone
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for line in lines[:5]:
        if not re.search(r'[@\d]', line) and len(line.split()) <= 5 and len(line) > 3:
            contact.name = line
            break

    # Location — look for city names
    indian_cities = ['bangalore', 'mumbai', 'delhi', 'hyderabad', 'chennai',
                     'pune', 'kolkata', 'ahmedabad', 'noida', 'gurgaon', 'remote']
    text_lower = text.lower()
    for city in indian_cities:
        if city in text_lower:
            contact.location = city.title()
            break

    return contact


def extract_skills(text: str) -> list[str]:
    """
    Extract skills by matching against known skills database.
    WHY this approach: LLMs hallucinate skills. Pattern matching against
    a curated list gives deterministic, accurate results for ATS matching.
    """
    text_lower = text.lower()
    found_skills = []
    for skill in KNOWN_SKILLS:
        # Use word boundary matching to avoid partial matches
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found_skills.append(skill)
    return sorted(found_skills)


def extract_experience_years(text: str) -> float:
    """Extract total years of experience from text."""
    # Look for explicit mentions
    patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'(\d+)\+?\s*years?\s*experience',
        r'experience\s*of\s*(\d+)\+?\s*years?',
    ]
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            return float(match.group(1))

    # Count date ranges as fallback
    date_ranges = re.findall(r'(20\d{2})\s*[-–]\s*(20\d{2}|present|current)', text.lower())
    if date_ranges:
        total = 0
        for start, end in date_ranges:
            end_year = 2026 if end in ['present', 'current'] else int(end)
            total += end_year - int(start)
        return float(min(total, 30))  # Cap at 30 to avoid bad parsing

    return 0.0


def extract_sections(text: str) -> dict:
    """Split resume text into sections by common headers."""
    section_headers = {
        'summary': ['summary', 'objective', 'profile', 'about'],
        'experience': ['experience', 'work experience', 'employment', 'work history', 'career'],
        'education': ['education', 'academic', 'qualification', 'degree'],
        'skills': ['skills', 'technical skills', 'core competencies', 'technologies'],
        'projects': ['projects', 'personal projects', 'key projects'],
    }

    sections = {}
    lines = text.split('\n')
    current_section = 'other'
    current_content = []

    for line in lines:
        line_lower = line.strip().lower()
        matched = False
        for section, keywords in section_headers.items():
            if any(kw in line_lower for kw in keywords) and len(line.strip()) < 40:
                if current_content:
                    sections[current_section] = '\n'.join(current_content)
                current_section = section
                current_content = []
                matched = True
                break
        if not matched:
            current_content.append(line)

    if current_content:
        sections[current_section] = '\n'.join(current_content)

    return sections


def parse_resume(file_bytes: bytes) -> ResumeProfile:
    """
    Main entry point. Takes PDF bytes, returns structured ResumeProfile.
    """
    raw_text = extract_text_from_pdf(file_bytes)
    sections = extract_sections(raw_text)

    profile = ResumeProfile(
        raw_text=raw_text,
        contact=extract_contact(raw_text),
        skills=extract_skills(raw_text),
        summary=sections.get('summary', '')[:500],
        total_years_experience=extract_experience_years(raw_text),
    )

    return profile
