"""Minimal Streamlit interface for the ATS Resume Optimizer."""

from __future__ import annotations

import streamlit as st

from resume_optimizer.config import get_settings
from resume_optimizer.exceptions import ResumeOptimizerError
from resume_optimizer.export import export_docx, export_pdf
from resume_optimizer.pipeline import optimize_resume


def _download_stem(name: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in name.strip())
    cleaned = cleaned.strip("_") or "optimized_resume"
    return f"{cleaned}_optimized"


st.set_page_config(page_title="ATS Resume Optimizer", layout="centered")
st.title("ATS Resume Optimizer")
st.write("Upload a resume, paste a job description, and generate an ATS-focused rewrite.")

try:
    get_settings(require_api_key=True)
    api_ready = True
except ResumeOptimizerError as exc:
    api_ready = False
    st.error(str(exc))

resume_file = st.file_uploader("Resume (PDF or DOCX)", type=["pdf", "docx"])
job_description = st.text_area("Job Description", height=220, placeholder="Paste the full job description here.")
optimize_clicked = st.button("Optimize Resume", type="primary", disabled=not api_ready)

if optimize_clicked:
    if resume_file is None:
        st.error("Please upload a PDF or DOCX resume.")
    elif not job_description.strip():
        st.error("Please paste a job description.")
    else:
        with st.spinner("Extracting, analyzing, and optimizing the resume..."):
            try:
                result = optimize_resume(
                    resume_file.name,
                    resume_file.getvalue(),
                    job_description,
                )
            except ResumeOptimizerError as exc:
                st.session_state.pop("optimization_result", None)
                st.error(str(exc))
            except Exception as exc:  # noqa: BLE001 - keep the UI from crashing on unexpected failures
                st.session_state.pop("optimization_result", None)
                st.error(f"Unexpected error: {exc}")
            else:
                st.session_state["optimization_result"] = result
                st.session_state["optimized_docx"] = export_docx(result.optimized_resume)
                st.session_state["optimized_pdf"] = export_pdf(result.optimized_resume)
                st.session_state["download_stem"] = _download_stem(result.optimized_resume.name)

result = st.session_state.get("optimization_result")
if result is not None:
    comparison = result.analysis.comparison
    st.subheader("ATS Compatibility Score")
    st.write(f"{comparison.ats_score} / 100")
    st.caption("Estimated score for guidance only. This is not a guaranteed ATS ranking.")
    if comparison.score_explanation:
        st.write(comparison.score_explanation)

    st.subheader("Resume Analysis")
    st.write(comparison.analysis_summary)
    if comparison.strengths:
        st.write("Strengths")
        for item in comparison.strengths:
            st.write(f"- {item}")
    if comparison.weaknesses:
        st.write("Weaknesses")
        for item in comparison.weaknesses:
            st.write(f"- {item}")
    if comparison.relevant_skills_not_highlighted:
        st.write("Relevant skills that should be highlighted")
        for item in comparison.relevant_skills_not_highlighted:
            st.write(f"- {item}")
    if comparison.experience_to_emphasize:
        st.write("Experience to emphasize")
        for item in comparison.experience_to_emphasize:
            st.write(f"- {item}")
    if comparison.sections_to_improve:
        st.write("Sections that need improvement")
        for item in comparison.sections_to_improve:
            st.write(f"- {item}")

    st.subheader("Matched Keywords")
    st.write(", ".join(comparison.matched_keywords) if comparison.matched_keywords else "None identified.")

    st.subheader("Missing Keywords")
    st.write(", ".join(comparison.missing_keywords) if comparison.missing_keywords else "None identified.")

    st.subheader("Optimization Summary")
    for item in result.optimization_summary:
        st.write(f"- {item}")
    for note in result.validation_notes:
        st.write(f"- {note}")

    st.subheader("Optimized Resume")
    st.text(result.optimized_resume_text)

    st.subheader("Download Options")
    stem = st.session_state.get("download_stem", "optimized_resume")
    docx_bytes = st.session_state.get("optimized_docx")
    pdf_bytes = st.session_state.get("optimized_pdf")
    if docx_bytes:
        st.download_button(
            "Download DOCX",
            data=docx_bytes,
            file_name=f"{stem}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    if pdf_bytes:
        st.download_button(
            "Download PDF",
            data=pdf_bytes,
            file_name=f"{stem}.pdf",
            mime="application/pdf",
        )
