"""Validate AI output against the original resume to prevent fabricated claims."""

from __future__ import annotations

import re
from collections.abc import Iterable

from resume_optimizer.models import ResumeDocument

NUMBER_RE = re.compile(
    r"""
    (?:\$\s?\d[\d,]*(?:\.\d+)?)
    |(?:\d+(?:\.\d+)?\s?%)
    |(?:\d+(?:\.\d+)?\s?[kKmMbB]\b)
    |(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?)
    |(?:\b\d+\.\d+\b)
    |(?:\b(?:19|20)\d{2}\b)
    |(?:\b\d{2,}\b)
    """,
    re.VERBOSE,
)
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.#/-]{1,}")
STOPWORDS = {
    "and",
    "the",
    "for",
    "with",
    "from",
    "that",
    "this",
    "into",
    "over",
    "under",
    "using",
    "used",
    "via",
    "per",
    "inc",
    "llc",
    "ltd",
    "co",
    "corp",
    "company",
    "university",
    "college",
    "school",
}


def resume_plain_text(resume: ResumeDocument) -> str:
    chunks: list[str] = [resume.name, resume.professional_summary]
    contact = resume.contact
    chunks.extend(
        [
            contact.email,
            contact.phone,
            contact.location,
            contact.linkedin,
            contact.website,
            contact.other,
        ]
    )
    chunks.extend(resume.skills)
    for job in resume.work_experience:
        chunks.extend([job.title, job.company, job.location, job.start_date, job.end_date, *job.bullets])
    for project in resume.projects:
        chunks.extend([project.name, project.role, project.dates, *project.bullets])
    for edu in resume.education:
        chunks.extend([edu.degree, edu.institution, edu.location, edu.graduation_date, *edu.details])
    for cert in resume.certifications:
        chunks.extend([cert.name, cert.issuer, cert.date])
    for section in resume.other_sections:
        chunks.append(section.heading)
        chunks.extend(section.items)
    return "\n".join(chunk for chunk in chunks if chunk)


def collect_validation_issues(original_text: str, optimized: ResumeDocument) -> list[str]:
    issues: list[str] = []
    original_norm = _normalize(original_text)
    optimized_text = resume_plain_text(optimized)

    if optimized.name.strip() and not _supported_phrase(optimized.name, original_norm):
        issues.append(f"Candidate name '{optimized.name}' is not supported by the original resume.")

    for job in optimized.work_experience:
        if job.company.strip() and not _supported_phrase(job.company, original_norm):
            issues.append(f"Employer '{job.company}' is not present in the original resume.")
        if job.title.strip() and not _supported_phrase(job.title, original_norm, loose=True):
            issues.append(f"Job title '{job.title}' is not supported by the original resume.")

    for edu in optimized.education:
        if edu.institution.strip() and not _supported_phrase(edu.institution, original_norm):
            issues.append(f"School '{edu.institution}' is not present in the original resume.")
        if edu.degree.strip() and not _supported_phrase(edu.degree, original_norm, loose=True):
            issues.append(f"Degree '{edu.degree}' is not supported by the original resume.")

    original_certs = original_norm
    for cert in optimized.certifications:
        if cert.name.strip() and not _supported_phrase(cert.name, original_certs, loose=True):
            issues.append(f"Certification '{cert.name}' is not present in the original resume.")

    for project in optimized.projects:
        if project.name.strip() and not _supported_phrase(project.name, original_norm, loose=True):
            issues.append(f"Project '{project.name}' is not present in the original resume.")

    invented_numbers = _invented_numbers(original_text, optimized_text)
    for number in invented_numbers:
        issues.append(f"Numeric claim '{number}' does not appear in the original resume.")

    invented_skills = [
        skill for skill in optimized.skills if skill.strip() and not _supported_skill(skill, original_norm)
    ]
    for skill in invented_skills:
        issues.append(f"Skill '{skill}' is not supported by the original resume.")

    return _unique(issues)


def sanitize_optimized_resume(original_text: str, optimized: ResumeDocument) -> tuple[ResumeDocument, list[str]]:
    """Drop clearly unsupported items when a repair pass is not enough."""
    notes: list[str] = []
    original_norm = _normalize(original_text)
    cleaned = optimized.model_copy(deep=True)

    cleaned.work_experience = [
        job
        for job in cleaned.work_experience
        if not job.company.strip() or _supported_phrase(job.company, original_norm)
    ]
    cleaned.education = [
        edu
        for edu in cleaned.education
        if not edu.institution.strip() or _supported_phrase(edu.institution, original_norm)
    ]
    cleaned.certifications = [
        cert
        for cert in cleaned.certifications
        if not cert.name.strip() or _supported_phrase(cert.name, original_norm, loose=True)
    ]
    cleaned.projects = [
        project
        for project in cleaned.projects
        if not project.name.strip() or _supported_phrase(project.name, original_norm, loose=True)
    ]

    kept_skills: list[str] = []
    for skill in cleaned.skills:
        if _supported_skill(skill, original_norm):
            kept_skills.append(skill)
        else:
            notes.append(f"Removed unsupported skill: {skill}")
    cleaned.skills = kept_skills

    invented = set(_invented_numbers(original_text, resume_plain_text(cleaned)))
    if invented:
        notes.append(
            "Some numeric claims could not be verified against the original resume and should be reviewed: "
            + ", ".join(sorted(invented))
        )
    return cleaned, notes


def _invented_numbers(original_text: str, optimized_text: str) -> list[str]:
    original_numbers = {_canonical_number(match.group(0)) for match in NUMBER_RE.finditer(original_text)}
    invented: list[str] = []
    for match in NUMBER_RE.finditer(optimized_text):
        raw = match.group(0)
        canonical = _canonical_number(raw)
        if canonical and canonical not in original_numbers:
            invented.append(raw.strip())
    return _unique(invented)


def _supported_skill(skill: str, original_norm: str) -> bool:
    skill_norm = _normalize(skill)
    if not skill_norm:
        return True
    if skill_norm in original_norm:
        return True
    tokens = [token for token in TOKEN_RE.findall(skill.lower()) if token not in STOPWORDS]
    if not tokens:
        return skill_norm in original_norm
    hits = sum(1 for token in tokens if token in original_norm)
    return hits / len(tokens) >= 0.6


def _supported_phrase(phrase: str, original_norm: str, *, loose: bool = False) -> bool:
    phrase_norm = _normalize(phrase)
    if not phrase_norm:
        return True
    if phrase_norm in original_norm:
        return True
    tokens = [token for token in TOKEN_RE.findall(phrase.lower()) if token not in STOPWORDS and len(token) > 1]
    if not tokens:
        return False
    hits = sum(1 for token in tokens if token in original_norm)
    threshold = 0.5 if loose else 0.7
    return hits / len(tokens) >= threshold


def _canonical_number(value: str) -> str:
    return re.sub(r"[^\d.]", "", value.lower())


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result
