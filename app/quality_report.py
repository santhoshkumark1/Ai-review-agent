import json
from pathlib import Path

from app.schemas import ReviewRequest
from app.reviewer import review_outline
from app.evaluator import calculate_metrics


with open("data/sample_cases.json") as file:
    cases = json.load(file)

report = []

for case in cases:

    request = ReviewRequest(**case)

    result = review_outline(request)

    corrected_request = ReviewRequest(
        source_outline=request.source_outline,
        extracted_outline=result.corrected_outline
    )

    corrected_review = review_outline(corrected_request)

    report.append({
        "case_id": case["id"],
        "subject": case["subject"],
        "original_source": request.source_outline,
        "before_outline": request.extracted_outline,
        "after_outline": result.corrected_outline,
        "expected_errors": case["expected_errors"],
        "detected_errors": [
            error.model_dump()
            for error in result.errors
        ],
        "before_error_count": result.total_errors,
        "after_error_count": corrected_review.total_errors,
        "correction_matches_source": (
            result.corrected_outline == request.source_outline
        )
    })

Path("results").mkdir(exist_ok=True)

with open("results/quality_report.json", "w") as file:
    json.dump(report, file, indent=2)

print("Before and after quality report generated.")

for case in report:
    print(
        case["case_id"],
        "| Before:", case["before_error_count"],
        "| After:", case["after_error_count"]
    )