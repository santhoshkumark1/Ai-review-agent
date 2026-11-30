# AI Outline Review Agent

## Project Overview

An educational outline review application that
compares extracted outlines against trusted source
outlines and identifies:

- Missing topics and learning objectives
- Invented topics and objectives
- Duplicate topics
- Incorrect topic ordering

The AI reviewer is the main feature. A deterministic
reviewer serves as a comparison baseline and as an
exact-match check on the AI output.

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

Result: 44 automated tests passed (see results/test_results.txt).

## Run Evaluation

Rule-based baseline on the development set:

```bash
python -m app.compare --output results/dev_report.json
```

Held-out synthetic set:

```bash
python -m app.compare --dataset data/validation_cases.json --output results/validation_report.json
```

Add `--ai` to either command to also run the AI reviewer
(calls the OpenAI API; requires `OPENAI_API_KEY`).

Each report contains, per case: detected, missed and
false-positive errors; the before and after outlines;
the gold reference outline; before/after quality error
counts; retry attempts; human-review flags; and token usage.

## How Review Works

1. **Detect.** The AI reviewer (prompt 3.0) compares the
   source and extracted outlines semantically and reports
   missing, invented, duplicate and incorrect-order items.
   Learning objectives are treated as outline items.
2. **Validate against the inputs.** Every reported topic
   must be copied from the correct outline, and must not
   contradict an exact match (for example, "missing" for a
   topic that is plainly present).
3. **Retry and stop.** If the response is unparseable or
   ungrounded, the model is told what was wrong and retried
   once. After two attempts, ungrounded errors are dropped
   and the result is flagged `needs_human_review`.
4. **Correct.** The corrected outline is built by applying
   the validated errors to the extracted outline: invented
   and duplicate items are removed, moved items are
   reordered and missing items are inserted. Undetected
   errors stay in the outline, so the after-quality score
   depends on detection quality. No new content is added.

The deterministic reviewer uses the same correction step.
It serves as the comparison baseline and as the exact-match
cross-check in step 2.

## Measuring Before/After Quality

For each case, a gold reference outline is built by applying
the labelled errors to the extracted outline. Labelled
paraphrases keep their extracted wording. Quality errors are
the number of differences from that reference, before and
after review.

## Evaluation Results

Datasets: 14 development cases, 10 held-out cases (synthetic;
synthetic data approved by the hiring contact). Labels follow
the conventions in the AI prompt (ties in ordering flag the
later item).

### Rule-based baseline (current code)

| Metric | Development | Held-out |
|---|---:|---:|
| Precision | 62.96% | 64.71% |
| Recall | 100% | 100% |
| F1-score | 77.27% | 78.57% |
| Case accuracy | 10/14 | 8/10 |
| Quality errors before → after | 17 → 10 | 11 → 6 |
| Cases improved / worsened | 9 / 2 | 7 / 2 |

All baseline false positives come from paraphrases
(e.g. "Cell structure" vs "Structure of cells"), which
exact matching cannot recognize. The quality metric counts
replacing a valid paraphrase with source wording as two
differences, so paraphrase cases can get worse after review.

### AI reviewer (gpt-4o-mini, prompt 3.0) vs baseline

| Metric | Baseline dev | AI dev (run 1 / run 2) | Baseline held-out | AI held-out |
|---|---:|---:|---:|---:|
| Precision | 62.96% | 61.54% / 61.54% | 64.71% | 58.82% |
| Recall | 100% | 94.12% / 94.12% | 100% | 90.91% |
| F1-score | 77.27% | 74.42% / 74.42% | 78.57% | 71.43% |
| Case accuracy | 10/14 | 8/14 / 9/14 | 8/10 | 6/10 |
| Quality errors before → after | 17 → 10 | 17 → 7 / 17 → 8 | 11 → 6 | 11 → 7 |
| Flagged for teacher review | 0 | 1 / 2 | 0 | 0 |
| Tokens | 0 | 7,918 / 7,921 | 0 | 6,337 |
| Run time | <0.01 s | 24.0 s / 22.8 s | <0.01 s | 16.7 s |

`results/dev_report.json` holds dev run 2;
`results/validation_report.json` holds the held-out run.

**Findings**

- **Review improves quality for both reviewers.** Quality
  errors fell from 17 to 7–10 (dev) and from 11 to 6–7
  (held-out).
- **The AI reviewer did not beat the baseline on detection.**
  F1 was 2.9 points lower on dev and 7.1 points lower on
  held-out. No accuracy improvement is claimed.
- **Paraphrases are still the main failure.** gpt-4o-mini
  still flagged most paraphrases as invented + missing
  (e.g. "Cell structure" vs "Structure of cells"), which
  is the case the AI reviewer was meant to handle. In
  case_007 it reported two invented items but only one
  missing, so the correction dropped "States of matter":
  a false positive that removed content.
- **Ordering is less reliable than the rule-based logic.**
  In case_014 and validation_010 the model flagged the
  wrong item as moved; in validation_010 the correction
  made the outline worse.
- **Grounding and retries worked as a safety net.** 5 of 24
  cases (run 2 dev + held-out) needed a second attempt after the check rejected
  ungrounded or contradictory errors (for example, calling
  "Food chains." invented when "Food chains" is in the
  source). In 2 dev cases the second attempt was still
  ungrounded, so the result was flagged for teacher review.
- **Run-to-run variation exists at temperature 0.**
  Precision/recall were identical across the two dev runs,
  but case accuracy (8 vs 9), after-quality (7 vs 8) and
  escalations (1 vs 2) changed.

**Cost.** Dev run: 6,688 input + 1,233 output tokens over
16 calls; held-out: 5,493 + 844 over 13 calls. At
gpt-4o-mini list prices ($0.15 / $0.60 per million input /
output tokens) that is about $0.0017 and $0.0013 per run.

**Implication.** A hybrid is the likely next step: use the
model only to decide which items match semantically, and
let deterministic code handle ordering, duplicates and
correction.

### Earlier results (prompt 2.0, 8 + 3 cases)

Kept for transparency in `results/archive_prompt_v2/`.
These used the earlier code, smaller datasets and a
correction step that copied the source outline.

| Metric | Baseline | AI V1 | AI V2 |
|---|---:|---:|---:|
| Development F1 | 71.43% | 60.87% | 69.23% |
| Held-out F1 | 75% | — | 44.44% |

## Limitations

- Small synthetic datasets; results are not statistically
  meaningful.
- The rule-based reviewer cannot recognize paraphrases.
- AI responses may vary between runs.
- Grounding catches hallucinated or contradictory topics but
  cannot verify semantic judgements (whether two items are
  really equivalent).
- Ordering labels can be ambiguous when several minimal
  moves exist; a fixed tie rule is used.
- Objectives are handled as flat outline items, without a
  unit/objective hierarchy.
- External API authorization is not enforced at the backend.

## Documentation

- [Architecture](docs/architecture.md)
- [Engineering Notes](docs/engineering_notes.md)

## Evaluation Evidence

- results/dev_report.json
- results/validation_report.json
- results/test_results.txt
- results/model_config.json
- results/archive_prompt_v2/ (earlier runs)

## Future Improvements

- Hybrid reviewer: model decides semantic matches only;
  code handles ordering, duplicates and correction.
- Compare a stronger model against gpt-4o-mini.
- Require a matching missing/invented pair before removing
  an item flagged as invented, to avoid content loss.
- Larger, independently labelled datasets.
- Unit/objective hierarchy in the schema.
- Backend authorization controls.
