"""Streamlit UI tests with mocked OpenAI calls."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from resume_optimizer.export import export_docx
from tests.test_core import SAMPLE_RESUME
from tests.test_pipeline_mock import _analysis, _optimization

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"

JOB_DESCRIPTION = (
    "Backend engineer role requiring Python, SQL, FastAPI, Docker, and Kubernetes experience."
)


def test_app_requires_api_key(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    at = AppTest.from_file(str(APP_PATH), default_timeout=10)
    at.run()
    assert not at.exception
    assert any("OPENAI_API_KEY" in str(error.value) for error in at.error)
    assert at.button[0].disabled


def test_app_requires_resume_and_job_description(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    at = AppTest.from_file(str(APP_PATH), default_timeout=10)
    at.run()
    at.button[0].click().run()
    assert any("upload a pdf or docx resume" in str(error.value).lower() for error in at.error)


def test_app_shows_analysis_and_downloads(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def fake_parse(client, settings, **kwargs):
        model = kwargs["response_model"]
        if model.__name__ == "AnalysisResponse":
            return _analysis()
        return _optimization()

    monkeypatch.setattr("resume_optimizer.pipeline.parse_structured_response", fake_parse)
    monkeypatch.setattr("resume_optimizer.pipeline.build_client", lambda settings: object())

    at = AppTest.from_file(str(APP_PATH), default_timeout=15)
    at.run()
    at.file_uploader[0].upload(
        "alex_morgan.docx",
        export_docx(SAMPLE_RESUME),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    at.text_area[0].input(JOB_DESCRIPTION)
    at.button[0].click().run()

    assert not at.exception
    markdown = " ".join(str(item.value) for item in at.markdown) + " ".join(
        str(item.value) for item in at.subheader
    )
    text_blob = markdown + " ".join(str(item.value) for item in at.text)
    assert "72 / 100" in text_blob or any("72 / 100" in str(item.value) for item in at.markdown) or any(
        "72" in str(getattr(item, "value", "")) for item in at.markdown
    )
    page_text = _page_text(at)
    assert "ATS Compatibility Score" in page_text
    assert "Matched Keywords" in page_text
    assert "Missing Keywords" in page_text
    assert "Kubernetes" in page_text
    assert "Optimization Summary" in page_text
    assert "Optimized Resume" in page_text
    assert "Northwind Labs" in page_text
    assert at.download_button  # DOCX and PDF download buttons


def _page_text(at: AppTest) -> str:
    chunks: list[str] = []
    for collection_name in (
        "title",
        "header",
        "subheader",
        "markdown",
        "text",
        "caption",
        "error",
        "info",
        "warning",
        "success",
        "write",
    ):
        collection = getattr(at, collection_name, None)
        if not collection:
            continue
        for item in collection:
            chunks.append(str(getattr(item, "value", item)))
    return "\n".join(chunks)
