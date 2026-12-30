"""Unit tests that do not require the OpenAI API."""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from docx import Document

from resume_optimizer.exceptions import FileValidationError
from resume_optimizer.export import export_docx, export_pdf
from resume_optimizer.extract import extract_resume_text, validate_upload
from resume_optimizer.models import (
    CertificationItem,
    ContactInfo,
    EducationItem,
    ExperienceItem,
    ResumeDocument,
)
from resume_optimizer.pipeline import validate_job_description
from resume_optimizer.render import render_resume_text
from resume_optimizer.validate import collect_validation_issues


SAMPLE_RESUME = ResumeDocument(
    name="Alex Morgan",
    contact=ContactInfo(
        email="alex.morgan@example.com",
        phone="555-0100",
        location="Austin, TX",
        linkedin="linkedin.com/in/alexmorgan",
    ),
    professional_summary="Software engineer with 5 years of experience building Python APIs.",
    skills=["Python", "SQL", "FastAPI", "Docker"],
    work_experience=[
        ExperienceItem(
            title="Software Engineer",
            company="Northwind Labs",
            location="Austin, TX",
            start_date="2021",
            end_date="Present",
            bullets=[
                "Built Python services for internal reporting.",
                "Improved API latency by 30%.",
            ],
        )
    ],
    education=[
        EducationItem(
            degree="B.S. Computer Science",
            institution="State University",
            graduation_date="2020",
        )
    ],
    certifications=[CertificationItem(name="AWS Certified Cloud Practitioner", issuer="Amazon", date="2022")],
)


def test_validate_rejects_unsupported_extension() -> None:
    try:
        validate_upload("resume.txt", b"hello world")
        raise AssertionError("Expected FileValidationError")
    except FileValidationError:
        pass


def test_job_description_validation() -> None:
    try:
        validate_job_description("too short")
        raise AssertionError("Expected FileValidationError")
    except FileValidationError:
        pass
    text = validate_job_description("We need a Python engineer with FastAPI and SQL experience.")
    assert "Python" in text


def test_docx_roundtrip_extraction() -> None:
    data = export_docx(SAMPLE_RESUME)
    extracted = extract_resume_text("resume.docx", data)
    assert "Alex Morgan" in extracted
    assert "Northwind Labs" in extracted
    assert "Python" in extracted
    assert "30%" in extracted


def test_pdf_roundtrip_extraction() -> None:
    data = export_pdf(SAMPLE_RESUME)
    extracted = extract_resume_text("resume.pdf", data)
    assert "Alex Morgan" in extracted
    assert "Northwind Labs" in extracted
    assert "FastAPI" in extracted


def test_render_contains_standard_headings() -> None:
    text = render_resume_text(SAMPLE_RESUME)
    assert "PROFESSIONAL SUMMARY" in text
    assert "WORK EXPERIENCE" in text
    assert "EDUCATION" in text
    assert "CERTIFICATIONS" in text


def test_validation_flags_fabricated_claims() -> None:
    original = render_resume_text(SAMPLE_RESUME)
    fabricated = SAMPLE_RESUME.model_copy(deep=True)
    fabricated.skills.append("Kubernetes")
    fabricated.certifications.append(CertificationItem(name="CISSP"))
    fabricated.work_experience[0].bullets.append("Increased revenue by 80%.")
    issues = collect_validation_issues(original, fabricated)
    joined = " ".join(issues).lower()
    assert "kubernetes" in joined
    assert "cissp" in joined
    assert "80" in joined


def test_exports_are_nonempty() -> None:
    assert export_docx(SAMPLE_RESUME)[:2] == b"PK"
    pdf = export_pdf(SAMPLE_RESUME)
    assert pdf.startswith(b"%PDF")
    document = pymupdf.open(stream=pdf, filetype="pdf")
    try:
        assert document.page_count >= 1
    finally:
        document.close()
    Document(io.BytesIO(export_docx(SAMPLE_RESUME)))


def test_sample_files_can_be_written(tmp_path: Path) -> None:
    docx_path = tmp_path / "sample.docx"
    pdf_path = tmp_path / "sample.pdf"
    docx_path.write_bytes(export_docx(SAMPLE_RESUME))
    pdf_path.write_bytes(export_pdf(SAMPLE_RESUME))
    assert extract_resume_text(docx_path.name, docx_path.read_bytes())
    assert extract_resume_text(pdf_path.name, pdf_path.read_bytes())
