# AI Outline Review Agent

## Project Overview

An educational outline review application that
compares extracted outlines against trusted source
outlines and identifies:

- Missing topics
- Invented topics
- Incorrect topic ordering

The application provides a deterministic reviewer
and an experimental LLM-powered reviewer.

## Technology Stack

- Python
- FastAPI
- Streamlit
- OpenAI API
- Pydantic
- Pytest

## Prerequisites

- Python 3.14.2 (tested version)
- pip
- OpenAI API key for optional AI mode

## Installation

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

For optional AI functionality, create a .env file
using .env.example.

External API usage must be authorized.

## Run the Backend

```bash
uvicorn app.main:app --reload
```

API documentation:

http://localhost:8000/docs

## Run the Dashboard

Open another terminal and activate the environment.

```bash
source venv/bin/activate
streamlit run frontend/dashboard.py
```

## Run Automated Tests

```bash
python -m pytest tests/ -v
```

Result: 25 automated tests passed.

## Run Evaluation

Rule-based evaluation:

```bash
python -m app.compare
```

Optional authorized AI evaluation:

```bash
python -m app.compare --ai
```

Generate before-and-after correction evidence:

```bash
python -m app.quality_report
```

Generate AI correction evidence (optional, requires an API key):

```bash
python -m app.ai_quality_report
```

## Development Evaluation Results

| Metric | Baseline | AI V1 | AI V2 |
|---|---:|---:|---:|
| Precision | 55.56% | 53.85% | 56.25% |
| Recall | 100% | 70% | 90% |
| F1-score | 71.43% | 60.87% | 69.23% |
| Case accuracy | 62.5% | 37.5% | 50% |

## Held-Out Synthetic Validation

| Metric | Baseline | AI V2 |
|---|---:|---:|
| Precision | 60% | 33.33% |
| Recall | 100% | 66.67% |
| F1-score | 75% | 44.44% |
| Case accuracy | 66.67% | 0% |

## Key Findings

Structured prompt refinement improved the AI
reviewer's development F1-score from 60.87%
to 69.23%.

However, the deterministic baseline performed
better on both development and held-out datasets.

The AI reviewer remains experimental.

## Limitations

- Evaluation uses small synthetic datasets.
- Rule-based matching cannot reliably recognize
  semantic paraphrases.
- AI responses may contain false positives or
  miss actual errors.
- Exact topic matching can penalize alternative
  but reasonable ordering labels.
- Correction restores the trusted source outline.
  This does not independently establish AI
  correction quality.
- Duplicate topics and complex learning objectives
  require further investigation.
- External API authorization is not enforced
  at the backend.

## Documentation

- [Architecture](docs/architecture.md)
- [Engineering Notes](docs/engineering_notes.md)

## Evaluation Evidence

- results/baseline_results.json
- results/comparison_v1.json
- results/comparison_v2.json
- results/quality_report.json
- results/validation_report.json

## AI Correction Quality

A separate evaluation of eight synthetic development
cases produced the following results:

- Completed reviews: 8/8
- True positives: 8
- False positives: 8
- False negatives: 2
- Exact source corrections: 8/8
- Remaining deterministic error flags: 0
- Total execution time: 14.945 seconds
- Average review latency: 1.87 seconds

All corrected outlines matched the trusted source.
However, error detection remains imperfect.

Additional evidence:
- results/ai_quality_report.json
- results/ai_quality_summary.json
- results/model_config.json
- results/test_results.txt
- ```bash
  python -m app.compare --ai --output results/ai_correction_evidence.json
  ```

## Future Improvements

- Hybrid semantic and deterministic validation.
- Larger independently labelled datasets.
- Improved semantic matching.
- Backend authorization controls.
- Token usage and cost tracking.
