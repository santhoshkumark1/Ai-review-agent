from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_review_endpoint():
    response = client.post(
        "/review",
        json={
            "source_outline": ["Fractions", "Decimals"],
            "extracted_outline": ["Fractions"]
        }
    )

    assert response.status_code == 200
    assert response.json()["total_errors"] == 1


def test_empty_source():
    response = client.post(
        "/review",
        json={
            "source_outline": [],
            "extracted_outline": ["Fractions"]
        }
    )

    assert response.status_code == 422


def test_blank_topic():
    response = client.post(
        "/review",
        json={
            "source_outline": ["   "],
            "extracted_outline": []
        }
    )

    assert response.status_code == 422


def test_invalid_data_type():
    response = client.post(
        "/review",
        json={
            "source_outline": "Fractions",
            "extracted_outline": []
        }
    )

    assert response.status_code == 422


def test_missing_required_field():
    response = client.post(
        "/review",
        json={
            "source_outline": ["Fractions"]
        }
    )

    assert response.status_code == 422