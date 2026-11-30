# System Architecture

## Component Diagram

```mermaid
flowchart TD
    A[User] --> B[Streamlit Dashboard]
    B --> C[FastAPI Backend]
    C --> D[Pydantic Input Validation]
    D --> E{Review Mode}
    E --> G[AI Reviewer, prompt 3.0]
    G <--> H[OpenAI API]
    G --> V[Grounding Check vs Inputs]
    V -- invalid, attempt 1 --> G
    V -- invalid after 2 attempts --> R[Flag for Teacher Review]
    E --> F[Rule-Based Reviewer]
    V --> X[Apply Corrections to Extracted Outline]
    R --> X
    F --> X
    X --> I[Structured Review Response]
    I --> B
    J[Synthetic Dataset + Labels] --> K[Evaluation Engine]
    K --> F
    K --> G
    K --> L[Precision/Recall + Before/After Quality Reports]
```

## Components

- Streamlit: User interface for submitting outlines.
- FastAPI: REST API and request handling.
- Pydantic: Input and response validation.
- Rule-based reviewer: Deterministic error detection.
- AI reviewer: LLM-based semantic review (main feature).
- Grounding check: rejects AI errors not copied from the
  inputs or contradicting exact matches; retries once,
  then flags for teacher review.
- Correction step: applies validated errors to the
  extracted outline; never adds new content.
- Evaluation engine: Precision, recall, F1-score,
  false positives and false negatives.
- Pytest: Automated testing and failure simulation.

## Security

- API credentials are stored in environment variables.
- The .env file is excluded from version control.
- External API usage requires authorization.
- Synthetic data is used for development evaluation.

## Design Decisions

The rule-based reviewer provides a fast and
deterministic baseline.

The AI reviewer explores semantic understanding
and paraphrase recognition.

Both reviewers use a common response schema,
allowing consistent evaluation and comparison.