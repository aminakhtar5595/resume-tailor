"""Generate ATS-friendly DOCX and PDF resume files."""

from __future__ import annotations

import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

from resume_optimizer.models import ResumeDocument
from resume_optimizer.render import render_resume_text


def export_docx(resume: ResumeDocument) -> bytes:
    document = Document()
    _set_docx_defaults(document)

    name = document.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name.add_run(resume.name.strip() or "Candidate")
    run.bold = True
    run.font.size = Pt(16)
    run.font.name = "Calibri"

    contact_line = " | ".join(
        part.strip()
        for part in [
            resume.contact.email,
            resume.contact.phone,
            resume.contact.location,
            resume.contact.linkedin,
            resume.contact.website,
            resume.contact.other,
        ]
        if part and part.strip()
    )
    if contact_line:
        contact = document.add_paragraph()
        contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
        contact_run = contact.add_run(contact_line)
        contact_run.font.size = Pt(10)
        contact_run.font.name = "Calibri"

    if resume.professional_summary.strip():
        _add_heading(document, "Professional Summary")
        paragraph = document.add_paragraph(resume.professional_summary.strip())
        _style_body(paragraph)

    skills = [skill.strip() for skill in resume.skills if skill.strip()]
    if skills:
        _add_heading(document, "Skills")
        paragraph = document.add_paragraph(", ".join(skills))
        _style_body(paragraph)

    if resume.work_experience:
        _add_heading(document, "Work Experience")
        for job in resume.work_experience:
            title_line = " | ".join(part.strip() for part in [job.title, job.company, job.location] if part.strip())
            if title_line:
                paragraph = document.add_paragraph()
                run = paragraph.add_run(title_line)
                run.bold = True
                run.font.name = "Calibri"
                run.font.size = Pt(11)
            dates = " – ".join(part.strip() for part in [job.start_date, job.end_date] if part.strip())
            if dates:
                paragraph = document.add_paragraph(dates)
                _style_body(paragraph)
            for bullet in job.bullets:
                if bullet.strip():
                    paragraph = document.add_paragraph(bullet.strip(), style="List Bullet")
                    _style_body(paragraph)

    if resume.projects:
        _add_heading(document, "Projects")
        for project in resume.projects:
            title_line = " | ".join(
                part.strip() for part in [project.name, project.role, project.dates] if part.strip()
            )
            if title_line:
                paragraph = document.add_paragraph()
                run = paragraph.add_run(title_line)
                run.bold = True
                run.font.name = "Calibri"
                run.font.size = Pt(11)
            for bullet in project.bullets:
                if bullet.strip():
                    paragraph = document.add_paragraph(bullet.strip(), style="List Bullet")
                    _style_body(paragraph)

    if resume.education:
        _add_heading(document, "Education")
        for edu in resume.education:
            title_line = " | ".join(
                part.strip() for part in [edu.degree, edu.institution, edu.location] if part.strip()
            )
            if title_line:
                paragraph = document.add_paragraph()
                run = paragraph.add_run(title_line)
                run.bold = True
                run.font.name = "Calibri"
                run.font.size = Pt(11)
            if edu.graduation_date.strip():
                paragraph = document.add_paragraph(edu.graduation_date.strip())
                _style_body(paragraph)
            for detail in edu.details:
                if detail.strip():
                    paragraph = document.add_paragraph(detail.strip(), style="List Bullet")
                    _style_body(paragraph)

    if resume.certifications:
        _add_heading(document, "Certifications")
        for cert in resume.certifications:
            line = " | ".join(part.strip() for part in [cert.name, cert.issuer, cert.date] if part.strip())
            if line:
                paragraph = document.add_paragraph(line)
                _style_body(paragraph)

    for section in resume.other_sections:
        heading = section.heading.strip() or "Additional Information"
        items = [item.strip() for item in section.items if item.strip()]
        if not items:
            continue
        _add_heading(document, heading)
        for item in items:
            paragraph = document.add_paragraph(item, style="List Bullet")
            _style_body(paragraph)

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def export_pdf(resume: ResumeDocument) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=resume.name or "Optimized Resume",
    )
    styles = _pdf_styles()
    story = []

    story.append(Paragraph(_escape(resume.name.strip() or "Candidate"), styles["Name"]))
    contact_line = " | ".join(
        part.strip()
        for part in [
            resume.contact.email,
            resume.contact.phone,
            resume.contact.location,
            resume.contact.linkedin,
            resume.contact.website,
            resume.contact.other,
        ]
        if part and part.strip()
    )
    if contact_line:
        story.append(Paragraph(_escape(contact_line), styles["Contact"]))
    story.append(Spacer(1, 8))

    if resume.professional_summary.strip():
        story.append(Paragraph("PROFESSIONAL SUMMARY", styles["Section"]))
        story.append(Paragraph(_escape(resume.professional_summary.strip()), styles["Body"]))

    skills = [skill.strip() for skill in resume.skills if skill.strip()]
    if skills:
        story.append(Paragraph("SKILLS", styles["Section"]))
        story.append(Paragraph(_escape(", ".join(skills)), styles["Body"]))

    if resume.work_experience:
        story.append(Paragraph("WORK EXPERIENCE", styles["Section"]))
        for job in resume.work_experience:
            header = " | ".join(part.strip() for part in [job.title, job.company, job.location] if part.strip())
            if header:
                story.append(Paragraph(_escape(header), styles["Role"]))
            dates = " – ".join(part.strip() for part in [job.start_date, job.end_date] if part.strip())
            if dates:
                story.append(Paragraph(_escape(dates), styles["Meta"]))
            story.extend(_pdf_bullets(job.bullets, styles))
            story.append(Spacer(1, 6))

    if resume.projects:
        story.append(Paragraph("PROJECTS", styles["Section"]))
        for project in resume.projects:
            header = " | ".join(part.strip() for part in [project.name, project.role, project.dates] if part.strip())
            if header:
                story.append(Paragraph(_escape(header), styles["Role"]))
            story.extend(_pdf_bullets(project.bullets, styles))
            story.append(Spacer(1, 6))

    if resume.education:
        story.append(Paragraph("EDUCATION", styles["Section"]))
        for edu in resume.education:
            header = " | ".join(part.strip() for part in [edu.degree, edu.institution, edu.location] if part.strip())
            if header:
                story.append(Paragraph(_escape(header), styles["Role"]))
            if edu.graduation_date.strip():
                story.append(Paragraph(_escape(edu.graduation_date.strip()), styles["Meta"]))
            story.extend(_pdf_bullets(edu.details, styles))
            story.append(Spacer(1, 6))

    if resume.certifications:
        story.append(Paragraph("CERTIFICATIONS", styles["Section"]))
        for cert in resume.certifications:
            line = " | ".join(part.strip() for part in [cert.name, cert.issuer, cert.date] if part.strip())
            if line:
                story.append(Paragraph(_escape(line), styles["Body"]))

    for section in resume.other_sections:
        heading = (section.heading.strip() or "ADDITIONAL INFORMATION").upper()
        items = [item.strip() for item in section.items if item.strip()]
        if not items:
            continue
        story.append(Paragraph(_escape(heading), styles["Section"]))
        story.extend(_pdf_bullets(items, styles))

    if len(story) <= 3:
        story.append(Paragraph(_escape(render_resume_text(resume)), styles["Body"]))

    doc.build(story)
    return buffer.getvalue()


def _set_docx_defaults(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)
    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")


def _add_heading(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    run = paragraph.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(12)
    run.font.name = "Calibri"
    run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    paragraph.paragraph_format.space_before = Pt(10)
    paragraph.paragraph_format.space_after = Pt(4)


def _style_body(paragraph) -> None:
    paragraph.paragraph_format.space_after = Pt(2)
    for run in paragraph.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(11)


def _pdf_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "Name": ParagraphStyle(
            "Name",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=16,
            leading=20,
            alignment=1,
            spaceAfter=4,
        ),
        "Contact": ParagraphStyle(
            "Contact",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=9,
            leading=12,
            alignment=1,
            spaceAfter=6,
        ),
        "Section": ParagraphStyle(
            "Section",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=11,
            leading=14,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "Role": ParagraphStyle(
            "Role",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=10.5,
            leading=13,
            spaceBefore=4,
            spaceAfter=1,
        ),
        "Meta": ParagraphStyle(
            "Meta",
            parent=base["Normal"],
            fontName="Times-Italic",
            fontSize=9.5,
            leading=12,
            spaceAfter=2,
        ),
        "Body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=13,
            spaceAfter=4,
        ),
        "Bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=13,
        ),
    }


def _pdf_bullets(items: list[str], styles: dict[str, ParagraphStyle]) -> list:
    cleaned = [item.strip() for item in items if item and item.strip()]
    if not cleaned:
        return []
    flow_items = [
        ListItem(Paragraph(_escape(item), styles["Bullet"]), leftIndent=12, bulletColor="black")
        for item in cleaned
    ]
    return [
        ListFlowable(
            flow_items,
            bulletType="bullet",
            start="•",
            leftIndent=16,
            spaceBefore=1,
            spaceAfter=2,
        )
    ]


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
