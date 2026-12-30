# resume-tailor

**Your resume is missing the job’s language. Fix the match without inventing experience.**

`resume-tailor` reads a PDF or DOCX resume, compares it with a job description, and rewrites the resume for that role using only facts already in the original file.

Upload a resume, paste the posting, and get an estimated ATS score, keyword gaps, and a downloadable PDF or DOCX.

![Upload a resume and paste a job description](./assets/demo-input.png)

In this sample run, a backend resume is compared with a posting that asks for Python, FastAPI, SQL, Docker, and Kubernetes.

## See it in 30 seconds

```bash
git clone https://github.com/aminakhtar5595/resume-tailor.git
cd resume-tailor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your OpenAI API key to `.env`:

```bash
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
```

Then start the app:

```bash
streamlit run app.py
```

Open the local URL, upload a resume, paste a job description, and click **Optimize Resume**.

## What you get

| Output | What it tells you |
| --- | --- |
| ATS compatibility score | Estimated match from 0–100 |
| Resume analysis | Strengths, weaknesses, and sections to improve |
| Matched keywords | Terms already supported by the resume |
| Missing keywords | Job requirements the resume does not demonstrate |
| Optimization summary | What the rewrite changed |
| Optimized resume | Full ATS-friendly rewrite |
| PDF / DOCX | Downloadable final files |

The score is an estimate. It is not a ranking from Workday, Greenhouse, or Taleo.

![ATS score and resume analysis for the sample backend role](./assets/demo-analysis.png)

The sample resume scores **74 / 100**. Python, FastAPI, SQL, and Docker match. Kubernetes does not.

![Matched keywords, missing keywords, and optimization summary](./assets/demo-keywords.png)

## Run one optimization

1. Upload a text-based PDF or DOCX resume
2. Paste the full job description
3. Click **Optimize Resume**
4. Review the analysis
5. Download the rewritten resume as PDF or DOCX

The app keeps the loop small:

```text
Upload resume + paste job description
        → extract resume text
        → analyze the job
        → compare resume vs job
        → rewrite with original facts only
        → validate the AI output
        → download PDF / DOCX
```

## What the rewrite is allowed to do

The model may rephrase, reorder, and emphasize existing experience. It may not add claims the resume does not support.

| Allowed | Blocked |
| --- | --- |
| Stronger summary for the target role | Invented jobs, titles, or employers |
| Clearer bullets from existing work | Fabricated skills or certifications |
| Keywords already present in the resume | New numbers, percentages, or achievements |
| Standard ATS section headings | Pretending a missing requirement is present |

If the job asks for a skill the resume does not show, the tool lists it under **Missing Keywords**.

![Optimized resume preview using only facts from the original file](./assets/demo-resume.png)

![Download the optimized resume as DOCX or PDF](./assets/demo-downloads.png)

## Project layout

```text
app.py                      Minimal Streamlit UI
resume_optimizer/extract.py PDF and DOCX text extraction
resume_optimizer/pipeline.py Analyze, rewrite, and validate
resume_optimizer/export.py  PDF and DOCX generation
resume_optimizer/validate.py Factual-accuracy checks
tests/                      Extraction, export, and mocked optimize flow
```

## Tests

```bash
pytest -q
```

These tests cover file validation, PDF/DOCX extraction, resume export, fabrication checks, and the Streamlit flow with a mocked OpenAI layer. A live rewrite still needs a valid `OPENAI_API_KEY`.

## Why it exists

Most resume tools either score a file or rewrite it with extra claims. This project keeps the useful part of both:

1. Show where the resume misses the job
2. Rewrite only what the candidate actually did
3. Export a clean, ATS-friendly file

## Roadmap

- Live end-to-end run against the OpenAI API
- Switch the default model off deprecated `gpt-4o`
- Optional local model support for keyless use
- OCR for scanned PDF resumes

## Requirements

- Python 3.11+
- OpenAI API key
- Text-based PDF or DOCX resume

## License

MIT
