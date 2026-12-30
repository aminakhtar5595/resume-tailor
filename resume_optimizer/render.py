"""Render a structured resume as ATS-friendly plain text."""

from __future__ import annotations

from resume_optimizer.models import ContactInfo, ResumeDocument


def render_resume_text(resume: ResumeDocument) -> str:
    lines: list[str] = []
    if resume.name.strip():
        lines.append(resume.name.strip())

    contact_line = _contact_line(resume.contact)
    if contact_line:
        lines.append(contact_line)

    _add_section(lines, "PROFESSIONAL SUMMARY", [resume.professional_summary] if resume.professional_summary.strip() else [])
    _add_section(lines, "SKILLS", [", ".join(skill.strip() for skill in resume.skills if skill.strip())] if resume.skills else [])

    if resume.work_experience:
        lines.extend(["", "WORK EXPERIENCE"])
        for job in resume.work_experience:
            header = " | ".join(part for part in [job.title.strip(), job.company.strip(), job.location.strip()] if part)
            dates = " – ".join(part for part in [job.start_date.strip(), job.end_date.strip()] if part)
            if header:
                lines.append(header)
            if dates:
                lines.append(dates)
            for bullet in job.bullets:
                if bullet.strip():
                    lines.append(f"- {bullet.strip()}")
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    if resume.projects:
        lines.extend(["", "PROJECTS"])
        for project in resume.projects:
            header = " | ".join(part for part in [project.name.strip(), project.role.strip(), project.dates.strip()] if part)
            if header:
                lines.append(header)
            for bullet in project.bullets:
                if bullet.strip():
                    lines.append(f"- {bullet.strip()}")
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    if resume.education:
        lines.extend(["", "EDUCATION"])
        for edu in resume.education:
            header = " | ".join(
                part for part in [edu.degree.strip(), edu.institution.strip(), edu.location.strip()] if part
            )
            if header:
                lines.append(header)
            if edu.graduation_date.strip():
                lines.append(edu.graduation_date.strip())
            for detail in edu.details:
                if detail.strip():
                    lines.append(f"- {detail.strip()}")
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    if resume.certifications:
        lines.extend(["", "CERTIFICATIONS"])
        for cert in resume.certifications:
            item = " | ".join(part for part in [cert.name.strip(), cert.issuer.strip(), cert.date.strip()] if part)
            if item:
                lines.append(item)

    for section in resume.other_sections:
        heading = section.heading.strip().upper() or "ADDITIONAL INFORMATION"
        _add_section(lines, heading, [item.strip() for item in section.items if item.strip()])

    return "\n".join(lines).strip() + "\n"


def _add_section(lines: list[str], heading: str, items: list[str]) -> None:
    cleaned = [item.strip() for item in items if item and item.strip()]
    if not cleaned:
        return
    lines.extend(["", heading])
    lines.extend(cleaned)


def _contact_line(contact: ContactInfo) -> str:
    parts = [
        contact.email.strip(),
        contact.phone.strip(),
        contact.location.strip(),
        contact.linkedin.strip(),
        contact.website.strip(),
        contact.other.strip(),
    ]
    return " | ".join(part for part in parts if part)
