"""Pydantic models for extraction, analysis, and optimization."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ContactInfo(StrictModel):
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    website: str = ""
    other: str = ""


class ExperienceItem(StrictModel):
    title: str
    company: str
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(StrictModel):
    name: str
    role: str = ""
    dates: str = ""
    bullets: list[str] = Field(default_factory=list)


class EducationItem(StrictModel):
    degree: str
    institution: str
    location: str = ""
    graduation_date: str = ""
    details: list[str] = Field(default_factory=list)


class CertificationItem(StrictModel):
    name: str
    issuer: str = ""
    date: str = ""


class OtherSection(StrictModel):
    heading: str
    items: list[str] = Field(default_factory=list)


class ResumeDocument(StrictModel):
    name: str
    contact: ContactInfo
    professional_summary: str = ""
    skills: list[str] = Field(default_factory=list)
    work_experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    other_sections: list[OtherSection] = Field(default_factory=list)


class JobAnalysis(StrictModel):
    job_title: str
    required_technical_skills: list[str] = Field(default_factory=list)
    required_soft_skills: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    required_qualifications: list[str] = Field(default_factory=list)
    years_of_experience: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    tools_and_technologies: list[str] = Field(default_factory=list)
    industry_terminology: list[str] = Field(default_factory=list)


class ComparisonResult(StrictModel):
    ats_score: int = Field(ge=0, le=100)
    score_explanation: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    relevant_skills_not_highlighted: list[str] = Field(default_factory=list)
    irrelevant_information: list[str] = Field(default_factory=list)
    weak_bullet_points: list[str] = Field(default_factory=list)
    missing_achievements: list[str] = Field(default_factory=list)
    experience_to_emphasize: list[str] = Field(default_factory=list)
    sections_to_improve: list[str] = Field(default_factory=list)
    analysis_summary: str

    @field_validator("ats_score", mode="before")
    @classmethod
    def clamp_score(cls, value: object) -> int:
        try:
            score = int(round(float(value)))  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise ValueError("ats_score must be a number") from exc
        return max(0, min(100, score))


class AnalysisResponse(StrictModel):
    extracted_resume: ResumeDocument
    job_analysis: JobAnalysis
    comparison: ComparisonResult


class OptimizationResponse(StrictModel):
    optimized_resume: ResumeDocument
    optimization_summary: list[str] = Field(default_factory=list)


class OptimizationResult(StrictModel):
    original_resume_text: str
    job_description: str
    analysis: AnalysisResponse
    optimized_resume: ResumeDocument
    optimization_summary: list[str]
    validation_notes: list[str] = Field(default_factory=list)
    optimized_resume_text: str
