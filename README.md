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

Result: 46 automated tests passed (see results/test_results.txt).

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

Datasets are synthetic (approved by the hiring contact):

| Category | Development | Held-out | What it contains |
|---|---:|---:|---|
| `original` | 14 | 10 | Mostly exact wording with real errors; some paraphrases |
| `ocr_messy` | 6 | 5 | OCR-style typos, abbreviations and misread objectives, plus real errors |

Labels follow the conventions in the AI prompt (ties in
ordering flag the later item). Typos and abbreviations of a
source topic are labelled as **not** errors. The held-out
OCR cases were written separately and evaluated once.

### Detection: rule-based vs AI (gpt-4o-mini, prompt 3.0)

| Category | Metric | Rules dev | AI dev | Rules held-out | AI held-out |
|---|---|---:|---:|---:|---:|
| original | Precision | 62.96% | 59.26% | 64.71% | 55.56% |
| original | Recall | 100% | 94.12% | 100% | 90.91% |
| original | F1-score | 77.27% | 72.73% | 78.57% | 68.97% |
| ocr_messy | Precision | 18.75% | 23.08% | 23.81% | 25.00% |
| ocr_messy | Recall | 100% | 100% | 100% | 100% |
| ocr_messy | F1-score | 31.58% | 37.50% | 38.46% | 40.00% |
| ocr_messy | False alarms | 26 | 20 | 16 | 15 |
| all | F1-score | 56.10% | 57.89% | 59.26% | 55.56% |

### Outline quality: errors before → after review

| Category | Rules dev | AI dev | Rules held-out | AI held-out |
|---|---:|---:|---:|---:|
| original | 17 → 10 | 17 → 7 | 11 → 6 | 11 → 6 |
| ocr_messy | 6 → 26 | 6 → 15 | 5 → 16 | 5 → 11 |

AI run: 12,674 tokens (dev, 20 cases, 36.8 s) and 9,111 tokens
(held-out, 15 cases, 26.4 s); about $0.005 in total at
gpt-4o-mini list prices. 1 dev case was flagged for teacher
review. Full per-case output: `results/dev_report.json`,
`results/validation_report.json`.

### Findings

- **On exact wording, review clearly improves quality** and
  rules are enough: errors fell from 17 to 7–10 (dev) and
  11 to 6 (held-out). The AI is slightly less accurate here.
- **On OCR-style text, rules raise many false alarms**: every
  typo becomes a "missing" + "invented" pair (26 false alarms
  for 6 real errors on dev).
- **gpt-4o-mini reduced those false alarms only slightly**
  (26 → 20 dev, 16 → 15 held-out). It recognised some typos
  and abbreviations (e.g. "Photosynthesls", "Cellular
  respiraton") but treated many others as different topics
  ("Weatherlng", "Punctuaton", "WWII"), and it added false
  ordering errors in 9 of 11 OCR cases.
- **Both reviewers found every real error in OCR cases**
  (100% recall); the difference is only in false alarms.
- **Metric caveat:** the quality metric compares against the
  extracted outline with labelled errors fixed, so a typo stays
  in the reference. A reviewer that replaces "Photosynthesls"
  with the correctly spelled source topic is counted as making
  two errors, although a teacher might prefer that outcome.
  For OCR cases, the detection table (false alarms) is the more
  meaningful measure.
- **Conclusion:** the AI's intended advantage, recognising
  misspelled or reworded topics, is real but small with
  gpt-4o-mini and prompt 3.0. No overall accuracy improvement
  over rules is claimed.

### Earlier AI runs on the original cases

Two earlier runs on the 14 original development cases gave
F1 74.42% both times, with case accuracy 8/14 and 9/14 and 1–2
cases flagged for teacher review, showing small run-to-run
variation at temperature 0.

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
  code handles ordering, duplicates and correction. This
  removes the AI's false ordering errors.
- Tell the model explicitly that OCR spelling errors refer
  to the same topic, and add fuzzy string matching for typos
  before calling the model; tune on development data only.
- Compare a stronger model against gpt-4o-mini.
- Require a matching missing/invented pair before removing
  an item flagged as invented, to avoid content loss.
- Larger, independently labelled datasets.
- Unit/objective hierarchy in the schema.
- Backend authorization controls.
