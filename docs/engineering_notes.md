# Engineering Notes

## 1. Problem and Scope

The objective is to review extracted educational
outlines before they are presented to teachers.

The reviewer detects missing topics, invented
topics and incorrect ordering.

The implementation focuses on Project P2 and
mid-level engineering requirements.

## 2. Assumptions

- The source outline is trusted and correctly ordered.
- Each outline contains a list of topics.
- Synthetic data is used because official development
  materials have not yet been received.
- Equivalent paraphrases should not be treated as errors.
- The application is a local prototype.

## 3. Technical Decisions

FastAPI provides the backend REST endpoints.
Streamlit provides a simple interactive interface.
Pydantic validates requests and responses.

Two review approaches were implemented:

- Deterministic rule-based review.
- Experimental LLM-powered review.

The deterministic reviewer is the default because
it performed better in the measured evaluations.

The AI reviewer explores semantic understanding
but introduces variability, latency and API costs.

## 4. Testing Strategy

Unit tests verify individual review functions
and evaluation calculations.

Integration tests verify API endpoints and
request validation.

Mocked AI tests simulate connection failures,
invalid JSON and invalid response schemas without
requiring external API calls.

All 25 automated tests passed.

Eight synthetic development cases and three
held-out synthetic cases were evaluated.

## 5. Evaluation Findings

Development F1-scores:

- Rule-based: 71.43%
- AI prompt V1: 60.87%
- AI prompt V2: 69.23%

Held-out validation F1-scores:

- Rule-based: 75%
- AI prompt V2: 44.44%

Prompt refinement improved development performance
but did not outperform the deterministic baseline.

Failed cases were retained for transparency.

## 6. Reliability and Security

- Input and response schema validation.
- API timeout of 30 seconds.
- Maximum of one configured SDK retry.
- Environment variables for API credentials.
- No real student or school records.
- Local application execution.

External API authorization must be confirmed.
The current UI confirmation is not a backend
authorization control.

## 7. Limitations

- Small synthetic evaluation datasets.
- Limited handling of semantic paraphrases.
- AI outputs may vary between requests.
- Ordering labels can be ambiguous.
- Duplicate topics require additional handling.
- Baseline correction restores the trusted source
  rather than independently reconstructing it.
- Actual token usage and API costs were not recorded.

## 8. AI Usage Disclosure

ChatGPT and Claude Code were used to assist with
implementation, prompt refinement, test development,
debugging and documentation.

Generated code was exercised through automated
tests, local application testing and evaluation.

The runtime AI reviewer uses the configured
OpenAI model.

## 9. Next Steps

- Evaluate official development materials.
- Combine semantic matching with deterministic
  validation.
- Improve handling of unresolved errors.
- Require teacher review when results are uncertain.
- Record token usage and estimated costs.
- Enforce backend authorization for external calls.

Recommended stopping rule: stop after a validated
review response or a bounded retry. Escalate
unresolved issues for human review.

## Dataset and API Approval

On November 28, 2026, the hiring representative
confirmed that both OpenAI API usage and the
synthetic evaluation dataset are permitted.

The evaluation contains eight synthetic development
cases and three held-out synthetic validation cases.

No real student or school records were used.

## Model Configuration and Cost

- Runtime model: gpt-4o-mini
- Prompt version: 2.0
- Temperature: 0
- Timeout: 30 seconds
- Maximum SDK retries: 1

The OpenAI API is usage-based. Actual token usage
and historical costs were not recorded.

Run cost can be estimated using input and output
token counts multiplied by the applicable model
token prices.

The deterministic reviewer and mocked automated
tests require no external API calls.

AI outputs may vary even with temperature set to 0.