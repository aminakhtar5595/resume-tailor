# ATS Resume Optimizer

A local utility that tailors an existing resume to a specific job description.

Upload a PDF or DOCX resume, paste a job description, and receive:

- An estimated ATS compatibility score (0–100)
- Resume analysis, matched keywords, and missing requirements
- An optimized resume you can download as PDF or DOCX

The tool rewrites and reorganizes **only information already present** in the original resume. It does not invent experience, skills, certifications, metrics, or qualifications.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your OpenAI API key to `.env`:

```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
```

## Run

```bash
streamlit run app.py
```

## Workflow

1. Extract resume text from PDF or DOCX
2. Analyze the job description
3. Compare the resume with the job requirements
4. Rewrite the resume with OpenAI using structured JSON
5. Validate the AI response for factual accuracy
6. Export the optimized resume as PDF and DOCX
