# AI Resume Analyzer and Job Matching System

An advisory resume-to-job matching project. Match scores are informational and must not be used as automatic hiring or rejection decisions.

## Stage 1: foundation

The application uses a `src`-layout Python package, environment-based Pydantic settings, and standard-library logging. The existing workspace virtual environment is Python 3.14.2. Current package metadata was checked for Python 3.14 support on Windows before selecting dependency ranges; compiled dependencies have compatible Windows wheels (PyMuPDF uses its stable ABI).

### Set up on Windows PowerShell

Use the existing virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
python --version
```

If PowerShell blocks activation, allow it for this terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Copy the example configuration only if you do not already have a local `.env`:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` locally before connecting to services. In particular, replace the example database password with a local PostgreSQL credential. `.env` is ignored by Git. Do not put real resumes or credentials in source control.

Install project dependencies when you are ready to set up the application:

```powershell
python -m pip install -r requirements.txt
```

Already-installed packages that meet the declared version ranges are retained by pip. Stage 1 does not install packages, alter the existing virtual environment, download models, or connect to PostgreSQL/Ollama.

The configured Ollama model defaults to the already-installed `qwen2.5:7b`. Sentence Transformers will use the separately configured model name; model weights are not included in the Python dependencies and may be downloaded on first use.

### Configuration

Settings use the `RESUME_ANALYZER_` environment-variable prefix and can be loaded from `.env`. `DATABASE_URL` is optional during initial setup, validated as a PostgreSQL URL when supplied, and stored as a secret value. Database connectivity will be checked in the persistence stage.

The defaults limit uploads to 10 MiB and job-description text to 50,000 characters. Service URLs and model names can be overridden in `.env` or the process environment.

### Tests

Run the focused Stage 1 configuration tests:

```powershell
python -m pytest tests\unit -q
```

The tests also use Python's standard `unittest` API and can be run without installing pytest:

```powershell
$env:PYTHONPATH = Join-Path $PWD "src"
python -m unittest discover -s tests\unit -v
```

## Stage 2: resume document parsing

The parsing service accepts PDF and DOCX bytes in memory. It does not save uploaded
documents or copy them to disk.

```python
from resume_analyzer.services.parsing import parse_resume_document

result = parse_resume_document(
    filename="resume.pdf",
    data=uploaded_bytes,
    content_type="application/pdf",
)
print(result.text)
```

Supported inputs require matching `.pdf` or `.docx` filenames and recognizable file
content. Invalid, corrupted, encrypted, empty, and scanned documents raise explicit
exceptions so callers can present safe, actionable errors. Scanned PDFs are not OCR
processed; they raise `ScannedPdfError` instead of returning empty text.

Run the Stage 2 parsing tests:

```powershell
$env:PYTHONPATH = Join-Path $PWD "src"
python -m pytest tests/unit/test_parsing.py -q
```

## Stage 3: resume and job-description extraction

Stage 3 extracts text evidence without inferring unsupported qualifications.

```python
from resume_analyzer.services.extraction import (
    compare_resume_to_job,
    extract_job_requirements,
    extract_resume,
)

resume = extract_resume(parsed_document.text)
job = extract_job_requirements(job_description_text)
evidence = compare_resume_to_job(resume, job)
```

The configurable catalog is in `resume_analyzer/services/skills.py`. Canonical
aliases are normalized, duplicate mentions are counted once per canonical skill
and evidence snippets are retained. Negated or preferred skills are marked
uncertain. Education and experience are emitted only when explicit text supports
them. Missing evidence is reported only by the resume/job comparison.

Run all Stage 1 to Stage 3 unit tests:

```powershell
$env:PYTHONPATH = Join-Path $PWD "src"
python -m pytest tests/unit -q
python -m unittest discover -s tests/unit -v
```

### Manual Stage 3 verification

To manually parse and extract the existing synthetic PDF and DOCX resumes and
compare them with a realistic synthetic AI/ML job description:

```powershell
$env:PYTHONPATH = Join-Path $PWD "src"
python tests/manual_test_stage3.py
```

The script prints actual text, skill evidence and matched/missing/uncertain
classification for both fixtures. It does not store uploaded documents or use
hardcoded extraction results.

## Stage 4: explainable baseline matching

Baseline matching combines evidence-based skill coverage with TF-IDF cosine
text similarity. It reports skill coverage separately and does not interpret
scores as hiring probabilities or automatic decisions.

```python
from resume_analyzer.services.matching import calculate_baseline_match

result = calculate_baseline_match(resume, job.text, evidence)
print(result.required_skill_coverage)
print(result.preferred_skill_coverage)
print(result.text_similarity)
print(result.overall_score)
```

Preferred and required requirements retain separate priority metadata. Preferred
requirements are not uncertain merely because they are preferred; uncertainty
means negation or ambiguous evidence in the actual text.

## Planned development stages

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for the architecture, privacy and safety decisions, implementation stages, and completion criteria.
