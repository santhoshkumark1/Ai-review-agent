# System Architecture

## Component Diagram

```mermaid
flowchart TD
    A[User] --> B[Streamlit Dashboard]
    B --> C[FastAPI Backend]
    C --> D[Pydantic Input Validation]
    D --> E{Review Mode}
    E --> F[Rule-Based Reviewer]
    E --> G[AI Reviewer]
    G --> H[OpenAI API]
    H --> G
    F --> I[Structured Review Response]
    G --> I
    I --> B
    J[Synthetic Dataset] --> K[Evaluation Engine]
    K --> F
    K --> G
    K --> L[Comparison Reports]
```

## Components

- Streamlit: User interface for submitting outlines.
- FastAPI: REST API and request handling.
- Pydantic: Input and response validation.
- Rule-based reviewer: Deterministic error detection.
- AI reviewer: LLM-based semantic review.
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