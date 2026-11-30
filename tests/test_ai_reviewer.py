from unittest.mock import patch, MagicMock

import httpx
from openai import APIConnectionError
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ReviewRequest
from app.schemas import ReviewError
from app.ai_reviewer import review_with_ai, ground_errors


client = TestClient(app)

payload = {
    "source_outline": ["Introduction to fractions"],
    "extracted_outline": ["Basics of fractions"]
}


@patch("app.ai_reviewer.OpenAI")
def test_ai_semantic_review(mock_openai):

    mock_response = MagicMock()

    mock_response.choices[0].message.content = """
    {
        "errors": [],
        "corrected_outline": ["Introduction to fractions"],
        "total_errors": 0
    }
    """

    mock_openai.return_value.chat.completions.create.return_value = (
        mock_response
    )

    result = review_with_ai(ReviewRequest(**payload))

    assert result.total_errors == 0
    # No errors: the extracted paraphrase is kept, not replaced.
    assert result.corrected_outline == ["Basics of fractions"]
    assert result.attempts == 1
    assert result.needs_human_review is False


@patch("app.main.review_with_ai")
def test_ai_service_unavailable(mock_review):

    mock_review.side_effect = APIConnectionError(
        request=httpx.Request(
            "POST", "https://api.openai.com"
        )
    )

    response = client.post("/review/ai", json=payload)

    assert response.status_code == 503


@patch("app.ai_reviewer.OpenAI")
def test_ai_invalid_json(mock_openai):

    mock_response = MagicMock()

    mock_response.choices[0].message.content = "Invalid JSON"

    mock_openai.return_value.chat.completions.create.return_value = (
        mock_response
    )

    response = client.post("/review/ai", json=payload)

    assert response.status_code == 502


@patch("app.ai_reviewer.OpenAI")
def test_ai_empty_response(mock_openai):

    mock_response = MagicMock()

    mock_response.choices[0].message.content = ""

    mock_openai.return_value.chat.completions.create.return_value = (
        mock_response
    )

    response = client.post("/review/ai", json=payload)

    assert response.status_code == 502


@patch("app.ai_reviewer.OpenAI")
def test_ai_invalid_schema(mock_openai):

    mock_response = MagicMock()

    mock_response.choices[0].message.content = """
    {
        "errors": [
            {
                "type": "unknown",
                "topic": "Fractions",
                "explanation": "Invalid error category"
            }
        ],
        "corrected_outline": ["Fractions"],
        "total_errors": 1
    }
    """

    mock_openai.return_value.chat.completions.create.return_value = (
        mock_response
    )

    response = client.post("/review/ai", json=payload)

    assert response.status_code == 502


def test_ai_invalid_input():

    response = client.post(
        "/review/ai",
        json={
            "source_outline": [],
            "extracted_outline": []
        }
    )

    assert response.status_code == 422

def _mock_reply(content):
    reply = MagicMock()
    reply.choices[0].message.content = content
    reply.usage.prompt_tokens = 100
    reply.usage.completion_tokens = 20
    reply.usage.total_tokens = 120
    return reply


ORDER_PAYLOAD = {
    "source_outline": ["Fractions", "Decimals", "Percents"],
    "extracted_outline": ["Fractions", "Percents", "Algebra"]
}

GOOD = """{"errors": [
  {"type": "missing", "topic": "Decimals", "explanation": "x"},
  {"type": "invented", "topic": "Algebra", "explanation": "x"}
]}"""

HALLUCINATED = """{"errors": [
  {"type": "missing", "topic": "Decimals", "explanation": "x"},
  {"type": "invented", "topic": "Geometry", "explanation": "x"}
]}"""


@patch("app.ai_reviewer.OpenAI")
def test_ai_correction_applied_to_extraction(mock_openai):
    mock_openai.return_value.chat.completions.create.return_value = (
        _mock_reply(GOOD)
    )

    result = review_with_ai(ReviewRequest(**ORDER_PAYLOAD))

    assert result.corrected_outline == ["Fractions", "Decimals", "Percents"]
    assert result.token_usage["total_tokens"] == 120


@patch("app.ai_reviewer.OpenAI")
def test_ai_retries_after_ungrounded_topic(mock_openai):
    create = mock_openai.return_value.chat.completions.create
    create.side_effect = [_mock_reply(HALLUCINATED), _mock_reply(GOOD)]

    result = review_with_ai(ReviewRequest(**ORDER_PAYLOAD))

    assert create.call_count == 2
    assert result.attempts == 2
    assert result.needs_human_review is False
    assert result.token_usage["total_tokens"] == 240
    # The retry tells the model what was wrong.
    feedback = create.call_args.kwargs["messages"][-1]["content"]
    assert "Geometry" in feedback


@patch("app.ai_reviewer.OpenAI")
def test_ai_escalates_when_still_ungrounded(mock_openai):
    create = mock_openai.return_value.chat.completions.create
    create.return_value = _mock_reply(HALLUCINATED)

    result = review_with_ai(ReviewRequest(**ORDER_PAYLOAD))

    assert create.call_count == 2
    assert result.needs_human_review is True
    assert [e.topic for e in result.errors] == ["Decimals"]
    assert any("Geometry" in w for w in result.warnings)


@patch("app.ai_reviewer.OpenAI")
def test_ai_invalid_json_then_valid(mock_openai):
    create = mock_openai.return_value.chat.completions.create
    create.side_effect = [_mock_reply("not json"), _mock_reply(GOOD)]

    result = review_with_ai(ReviewRequest(**ORDER_PAYLOAD))

    assert result.attempts == 2
    assert result.total_errors == 2


@patch("app.ai_reviewer.OpenAI")
def test_ai_invalid_json_stops_after_max_attempts(mock_openai):
    create = mock_openai.return_value.chat.completions.create
    create.return_value = _mock_reply("not json")

    response = client.post("/review/ai", json=ORDER_PAYLOAD)

    assert response.status_code == 502
    assert create.call_count == 2


def test_grounding_rejects_contradictions():
    request = ReviewRequest(**ORDER_PAYLOAD)
    errors = [
        ReviewError(type="missing", topic="Fractions", explanation="x"),
        ReviewError(type="invented", topic="Percents", explanation="x"),
        ReviewError(type="duplicate", topic="Algebra", explanation="x"),
        ReviewError(type="missing", topic="Decimals", explanation="x"),
        ReviewError(type="missing", topic="decimals", explanation="x"),
    ]

    grounded, problems = ground_errors(request, errors)

    assert [(e.type, e.topic) for e in grounded] == [("missing", "Decimals")]
    assert len(problems) == 3


def test_ai_missing_api_key_returns_503(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = client.post("/review/ai", json=payload)

    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]
