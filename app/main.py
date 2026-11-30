from fastapi import FastAPI, HTTPException
from openai import APIError, AuthenticationError, OpenAIError
from app.schemas import ReviewRequest, ReviewResponse
from app.reviewer import review_outline
from app.ai_reviewer import review_with_ai

app = FastAPI(
    title="Omnix360 AI Review Agent",
    description="Review educational outlines and identify extraction errors.",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Omnix360 AI Review Agent",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/review", response_model=ReviewResponse)
def review(request: ReviewRequest):
    return review_outline(request)


@app.post("/review/ai", response_model=ReviewResponse)
def ai_review(request: ReviewRequest):
    try:
        return review_with_ai(request)

    except AuthenticationError:
        raise HTTPException(
            status_code=503,
            detail="AI service rejected the API key. "
                   "Check OPENAI_API_KEY and restart the backend."
        )

    except APIError:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable."
        )

    except OpenAIError:
        # Raised by the client itself, e.g. when no API key is set.
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured. Set OPENAI_API_KEY "
                   "in .env and restart the backend."
        )

    except (ValueError, KeyError, TypeError, IndexError):
        raise HTTPException(
            status_code=502,
            detail="AI returned an invalid response."
        )