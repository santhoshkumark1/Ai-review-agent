from unittest.mock import patch, MagicMock

import httpx
from openai import APIConnectionError
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ReviewRequest
from app.ai_reviewer import review_with_ai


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
    assert result.corrected_outline == [
        "Introduction to fractions"
    ]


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