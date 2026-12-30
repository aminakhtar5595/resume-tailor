"""End-to-end resume optimization workflow."""

from __future__ import annotations

from resume_optimizer.ai import build_client, parse_structured_response
from resume_optimizer.config import (
    MAX_JOB_DESCRIPTION_CHARS,
    MAX_RESUME_CHARS,
    MIN_JOB_DESCRIPTION_CHARS,
    get_settings,
)
from resume_optimizer.exceptions import AIResponseError, FileValidationError
from resume_optimizer.extract import extract_resume_text
from resume_optimizer.models import (
    AnalysisResponse,
    OptimizationResponse,
    OptimizationResult,
    ResumeDocument,
)
from resume_optimizer.prompts import (
    ANALYSIS_SYSTEM_PROMPT,
    OPTIMIZATION_SYSTEM_PROMPT,
    REPAIR_SYSTEM_PROMPT,
    analysis_user_prompt,
    optimization_user_prompt,
    repair_user_prompt,
)
from resume_optimizer.render import render_resume_text
from resume_optimizer.validate import collect_validation_issues, sanitize_optimized_resume


def validate_job_description(job_description: str) -> str:
    text = (job_description or "").strip()
    if not text:
        raise FileValidationError("Please paste a job description.")
    if len(text) < MIN_JOB_DESCRIPTION_CHARS:
        raise FileValidationError("Job description is too short. Paste the full posting.")
    if len(text) > MAX_JOB_DESCRIPTION_CHARS:
        raise FileValidationError("Job description is too long. Please shorten it and try again.")
    return text


def optimize_resume(filename: str, file_bytes: bytes, job_description: str) -> OptimizationResult:
    settings = get_settings(require_api_key=True)
    resume_text = extract_resume_text(filename, file_bytes)
    if len(resume_text) > MAX_RESUME_CHARS:
        resume_text = resume_text[:MAX_RESUME_CHARS]
    jd_text = validate_job_description(job_description)

    client = build_client(settings)
    analysis = parse_structured_response(
        client,
        settings,
        system_prompt=ANALYSIS_SYSTEM_PROMPT,
        user_prompt=analysis_user_prompt(resume_text, jd_text),
        response_model=AnalysisResponse,
        temperature=0.1,
    )
    _validate_analysis(analysis)

    optimization = parse_structured_response(
        client,
        settings,
        system_prompt=OPTIMIZATION_SYSTEM_PROMPT,
        user_prompt=optimization_user_prompt(
            resume_text,
            jd_text,
            analysis.model_dump_json(indent=2),
        ),
        response_model=OptimizationResponse,
        temperature=0.2,
    )
    _validate_optimization(optimization)

    optimized = optimization.optimized_resume
    summary = list(optimization.optimization_summary)
    validation_notes: list[str] = []

    issues = collect_validation_issues(resume_text, optimized)
    if issues:
        repaired = parse_structured_response(
            client,
            settings,
            system_prompt=REPAIR_SYSTEM_PROMPT,
            user_prompt=repair_user_prompt(
                resume_text,
                optimized.model_dump_json(indent=2),
                issues,
            ),
            response_model=OptimizationResponse,
            temperature=0.0,
        )
        _validate_optimization(repaired)
        optimized = repaired.optimized_resume
        if repaired.optimization_summary:
            summary = list(repaired.optimization_summary)
        remaining = collect_validation_issues(resume_text, optimized)
        if remaining:
            optimized, sanitize_notes = sanitize_optimized_resume(resume_text, optimized)
            validation_notes.extend(sanitize_notes)
            leftover = collect_validation_issues(resume_text, optimized)
            leftover_blocking = [
                issue
                for issue in leftover
                if not issue.startswith("Numeric claim")
            ]
            if leftover_blocking:
                raise AIResponseError(
                    "The optimized resume still contained unsupported claims after validation. "
                    "Please try again."
                )
            validation_notes.extend(leftover)
        else:
            validation_notes.append(
                "A factual-accuracy review corrected unsupported claims in the first rewrite."
            )

    optimized = _preserve_identity(analysis.extracted_resume, optimized, resume_text)
    return OptimizationResult(
        original_resume_text=resume_text,
        job_description=jd_text,
        analysis=analysis,
        optimized_resume=optimized,
        optimization_summary=summary or ["Rewrote the resume for the target job using original facts."],
        validation_notes=validation_notes,
        optimized_resume_text=render_resume_text(optimized),
    )


def _validate_analysis(analysis: AnalysisResponse) -> None:
    if not analysis.extracted_resume.name and not analysis.extracted_resume.work_experience:
        if not analysis.extracted_resume.professional_summary and not analysis.extracted_resume.skills:
            raise AIResponseError("Resume analysis did not return usable structured content.")
    if not analysis.comparison.analysis_summary.strip():
        raise AIResponseError("Resume analysis was missing a summary.")
    if analysis.comparison.ats_score < 0 or analysis.comparison.ats_score > 100:
        raise AIResponseError("ATS score was outside the 0-100 range.")


def _validate_optimization(optimization: OptimizationResponse) -> None:
    resume = optimization.optimized_resume
    if not resume.name.strip() and not resume.work_experience and not resume.professional_summary.strip():
        raise AIResponseError("The optimized resume was incomplete.")
    if not resume.work_experience and not resume.education and not resume.skills:
        raise AIResponseError("The optimized resume did not include core sections.")


def _preserve_identity(
    extracted: ResumeDocument,
    optimized: ResumeDocument,
    original_text: str,
) -> ResumeDocument:
    """Keep original identity and credentials if the rewrite dropped them."""
    result = optimized.model_copy(deep=True)
    if not result.name.strip() and extracted.name.strip():
        result.name = extracted.name
    for field in ("email", "phone", "location", "linkedin", "website", "other"):
        current = getattr(result.contact, field)
        original = getattr(extracted.contact, field)
        if not str(current).strip() and str(original).strip():
            setattr(result.contact, field, original)

    if extracted.education and not result.education:
        result.education = extracted.education
    if extracted.certifications and not result.certifications:
        result.certifications = extracted.certifications
    if extracted.work_experience and not result.work_experience:
        result.work_experience = extracted.work_experience

    original_lower = original_text.lower()
    if result.contact.email and result.contact.email.lower() not in original_lower:
        result.contact.email = extracted.contact.email
    return result
