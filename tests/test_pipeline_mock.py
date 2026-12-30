"""Pipeline tests with a mocked OpenAI layer."""

from __future__ import annotations

from resume_optimizer.export import export_docx
from resume_optimizer.models import (
    AnalysisResponse,
    CertificationItem,
    ComparisonResult,
    ContactInfo,
    EducationItem,
    ExperienceItem,
    JobAnalysis,
    OptimizationResponse,
    ResumeDocument,
)
from resume_optimizer.pipeline import optimize_resume
from tests.test_core import SAMPLE_RESUME


def _analysis() -> AnalysisResponse:
    return AnalysisResponse(
        extracted_resume=SAMPLE_RESUME,
        job_analysis=JobAnalysis(
            job_title="Backend Engineer",
            required_technical_skills=["Python", "SQL", "Kubernetes"],
            required_soft_skills=["Communication"],
            keywords=["Python", "APIs", "SQL"],
            required_qualifications=["Bachelor's degree"],
            years_of_experience="3+",
            responsibilities=["Build APIs"],
            tools_and_technologies=["FastAPI", "Docker"],
            industry_terminology=["REST"],
        ),
        comparison=ComparisonResult(
            ats_score=72,
            score_explanation="Strong Python overlap with a missing Kubernetes requirement.",
            strengths=["Python API experience"],
            weaknesses=["Kubernetes is not demonstrated"],
            matched_keywords=["Python", "SQL", "FastAPI"],
            missing_keywords=["Kubernetes"],
            relevant_skills_not_highlighted=["Docker"],
            irrelevant_information=[],
            weak_bullet_points=["Built Python services for internal reporting."],
            missing_achievements=[],
            experience_to_emphasize=["Northwind Labs API work"],
            sections_to_improve=["Professional Summary"],
            analysis_summary="The resume matches core backend skills and is missing Kubernetes.",
        ),
    )


def _optimization(include_fabrication: bool = False) -> OptimizationResponse:
    resume = SAMPLE_RESUME.model_copy(deep=True)
    resume.professional_summary = (
        "Software engineer with 5 years of experience building Python APIs and SQL-backed services."
    )
    resume.work_experience[0].bullets = [
        "Built Python services for internal reporting.",
        "Improved API latency by 30%.",
    ]
    if include_fabrication:
        resume.skills.append("Kubernetes")
        resume.work_experience[0].bullets.append("Increased revenue by 80%.")
    return OptimizationResponse(
        optimized_resume=resume,
        optimization_summary=["Rewrote the summary around Python API work.", "Kept original metrics."],
    )


def test_optimize_resume_pipeline(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    calls = {"count": 0}

    def fake_parse(client, settings, **kwargs):
        calls["count"] += 1
        model = kwargs["response_model"]
        if model is AnalysisResponse:
            return _analysis()
        return _optimization()

    monkeypatch.setattr("resume_optimizer.pipeline.parse_structured_response", fake_parse)
    monkeypatch.setattr("resume_optimizer.pipeline.build_client", lambda settings: object())

    result = optimize_resume("resume.docx", export_docx(SAMPLE_RESUME), "Backend engineer role requiring Python, SQL, FastAPI, Docker, and Kubernetes.")
    assert result.analysis.comparison.ats_score == 72
    assert "Kubernetes" in result.analysis.comparison.missing_keywords
    assert "Python" in result.optimized_resume.skills
    assert "Kubernetes" not in result.optimized_resume.skills
    assert "Northwind Labs" in result.optimized_resume_text
    assert calls["count"] == 2


def test_optimize_resume_repairs_fabrications(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    calls = {"count": 0}

    def fake_parse(client, settings, **kwargs):
        calls["count"] += 1
        model = kwargs["response_model"]
        if model is AnalysisResponse:
            return _analysis()
        if calls["count"] == 2:
            return _optimization(include_fabrication=True)
        return _optimization()

    monkeypatch.setattr("resume_optimizer.pipeline.parse_structured_response", fake_parse)
    monkeypatch.setattr("resume_optimizer.pipeline.build_client", lambda settings: object())

    result = optimize_resume(
        "resume.docx",
        export_docx(SAMPLE_RESUME),
        "Backend engineer role requiring Python, SQL, FastAPI, Docker, and Kubernetes.",
    )
    assert "Kubernetes" not in result.optimized_resume.skills
    assert calls["count"] == 3
    assert any("factual-accuracy" in note for note in result.validation_notes)
