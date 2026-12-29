# AI Resume Analyzer and Job Matching System

## Project plan

This document describes the architecture and staged implementation for an internship portfolio project. Work will proceed one module at a time, with focused tests run and fixed before starting the next module. No implementation, dependency installation, or database changes are part of this planning stage.

## Current workspace and environment

- The project directory contains an existing `venv` and no application files or existing `PROJECT_PLAN.md`.
- The system Python and venv both report Python 3.14.2. Use the existing venv; do not install or replace Python. Check dependency and model-library compatibility with this interpreter before selecting pinned versions.
- The venv already includes NumPy, Pandas, scikit-learn, spaCy with `en_core_web_sm`, PyMuPDF, python-docx, PyTorch, and Pydantic.
- FastAPI, Streamlit, Sentence Transformers, SQLAlchemy, a PostgreSQL driver, HTTPX, and pytest are not currently installed in the venv. Add only project dependencies to a future `requirements.txt`; install them when implementation/setup requires them.
- Ollama is installed and already lists `qwen2.5:7b` and `nomic-embed-text:latest`. Reuse the existing Qwen model for recommendation generation; do not download another model.
- A PostgreSQL 18 Windows service is running. The `psql`/`postgres` commands were not found on PATH. Verify database connectivity and credentials through configuration during the persistence stage; do not assume a database or schema is already available.
- The workspace is not a Git repository.

## Proposed architecture

Use a `src`-layout Python package, with separate API, UI, domain, and infrastructure concerns:

```text
.
├── src/
│   └── resume_analyzer/
│       ├── api/                 # FastAPI routes, request/response schemas
│       ├── config.py            # Environment-based settings
│       ├── domain/              # Typed analysis/result models and rules
│       ├── services/
│       │   ├── parsing.py       # PDF/DOCX extraction
│       │   ├── extraction.py    # Resume/JD skills and section extraction
│       │   ├── matching.py      # Skill evidence, TF-IDF and semantic scores
│       │   └── recommendations.py
│       ├── persistence/         # SQLAlchemy models, repositories, migrations
│       └── ...                  # Shared application wiring as needed
├── frontend/
│   └── streamlit_app.py         # Streamlit screens and API client
├── tests/
│   ├── unit/
│   └── integration/
├── samples/
│   ├── resumes/                 # Clearly synthetic, non-personal fixtures
│   └── job_descriptions/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The API owns orchestration and validation. The Streamlit frontend communicates through the API rather than duplicating analysis logic. Domain services remain testable without a running web server, database, or Ollama instance. Database, embedding, and LLM integrations are isolated behind small service/repository boundaries so offline unit tests do not pretend to produce real model outputs.

## Analysis and safety decisions

- Treat uploaded files and job-description text as untrusted input. Enforce extension, MIME/content, and size limits; parse in memory where practical; avoid retaining original files unless explicitly needed. Never log resume text or credentials.
- Extract file text with PyMuPDF and python-docx. Handle unsupported, corrupt, encrypted, or text-empty files explicitly. A scanned PDF requires OCR, which is outside the initial scope and must be reported as unsupported rather than silently returning an empty analysis.
- Extract candidate skills and job requirements with a transparent, configurable skills catalog and NLP-assisted normalization. Keep explicit evidence snippets/locations for extracted items; distinguish absent evidence from confirmed lack of a skill.
- Make skill coverage and TF-IDF cosine similarity available as separate, explainable measures. Add semantic similarity using a documented Sentence Transformers model, with the model name configurable and loaded only when needed. Do not present any score as a probability, objective truth, hiring recommendation, or rejection basis.
- Report matched, missing-from-resume, and uncertain skills distinctly. Recommendations should be actionable but grounded in extracted resume evidence and job requirements.
- Send only the minimum necessary text to the locally running Ollama service. Prompt Qwen to use provided evidence only, avoid inventing qualifications or achievements, and return a constrained structured response. Validate its response; label generated text as suggestions for the user to verify, not verified resume facts. Handle Ollama unavailable/invalid-response conditions explicitly.
- Keep analysis usable when optional semantic or LLM services are unavailable by reporting that capability as unavailable; do not fabricate fallback model results.
- Persist only the information necessary for the user-facing workflow. Keep secrets and database URLs in environment variables, use parameterized ORM queries, and document retention/deletion behavior. Avoid demographic inference and automated employment decisions.

## Staged implementation

Complete each stage in order. For every stage, add focused tests, run them, and resolve failures before proceeding. Add a short README section when the relevant workflow becomes runnable.

1. **Project foundation and configuration**
   - Create the package/test layout, settings validation, logging setup, `.gitignore`, `.env.example`, and dependency manifest.
   - Confirm a compatible supported Python/dependency set using the existing Python 3.14 venv; document any runtime constraint rather than replacing Python.
   - Test settings defaults, invalid/missing configuration, and that secrets are not emitted in logs.
2. **Resume document parsing**
   - Implement PDF/DOCX extraction, upload/file limits, and clear parse errors.
   - Add synthetic fixtures and tests for valid PDF/DOCX, empty/corrupt files, unsupported type, and size limits.
3. **Resume and job-description extraction**
   - Add typed candidate/job models, skills catalog normalization, and NLP-assisted extraction of skills, education, and experience.
   - Preserve evidence and uncertainty; do not infer unsupported dates, degrees, seniority, or skills.
   - Test normalization, aliases, duplicate mentions, section boundaries, and evidence attribution with synthetic inputs.
4. **Explainable baseline matching**
   - Implement per-skill evidence matching, missing/uncertain skills, TF-IDF cosine similarity, and a documented score breakdown.
   - Test exact/alias matches, no-overlap and empty inputs, score bounds, stable explanations, and the advisory-only output language.
5. **Semantic matching**
   - Add a Sentence Transformers adapter with an explicit configurable model and lazy loading.
   - Test service behavior using a deterministic fake adapter only in unit tests; separately provide an opt-in local-model check that is clearly an actual model run.
6. **Ollama recommendations**
   - Integrate with the existing local Ollama endpoint and configured `qwen2.5:7b` model.
   - Require evidence-grounded structured output, validate it, and expose unavailable/malformed-service errors without success-shaped fallbacks.
   - Unit-test prompt construction and validation without representing a fake LLM response as a real prediction. Keep a separate opt-in integration test for a running Ollama service.
7. **PostgreSQL persistence**
   - Add SQLAlchemy entities/repositories and schema migrations for analysis records, with explicit retention choices and no unnecessary raw-file storage.
   - Configure connection details through environment variables and verify the existing PostgreSQL service can be reached before claiming persistence works.
   - Test repository behavior against an isolated test database; integration tests must not mutate a user's existing database.
8. **FastAPI backend**
   - Add validated endpoints for health, resume/job analysis, and retrieval/deletion of persisted analyses as appropriate.
   - Enforce upload limits, safe errors, request identifiers, and non-sensitive logging.
   - Test API schemas, invalid input, parsing/service failures, and a database-backed end-to-end analysis path.
9. **Streamlit frontend**
   - Build the upload/job-description flow, progress/error states, score component explanations, matched/missing skills, and evidence-grounded recommendations.
   - Clearly show that scores are advisory and never automatic hiring/rejection decisions.
   - Validate using API tests and a manual local UI run; do not make claims based only on mock display data.
10. **Samples, documentation, and final validation**
    - Provide synthetic, clearly labeled sample resumes and job descriptions with no real personal information.
    - Document setup, configuration, architecture, model behavior, privacy/security limits, API use, and commands to run tests, API, and UI.
    - Run focused tests after each module, then the complete test suite and documented startup checks. State clearly which external integrations were actually exercised.

## Completion criteria

- PDF and DOCX input produce either extracted text or a clear, actionable error.
- Skill and similarity outputs include explanations/evidence and do not misrepresent missing evidence as proof of missing ability.
- Semantic and LLM results come from the configured real local services, or are explicitly reported unavailable; test doubles are confined to tests.
- Recommendations do not add unverified resume claims.
- API, Streamlit, and PostgreSQL use the same service/domain behavior and validated data contracts.
- Synthetic sample data, setup instructions, and unit/integration tests are included.
- The interface and documentation consistently state that the scores are advisory and are not automated hiring or rejection decisions.
