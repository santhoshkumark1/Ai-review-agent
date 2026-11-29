import json
import time
from pathlib import Path

from app.schemas import ReviewRequest
from app.ai_reviewer import review_with_ai, MODEL, PROMPT_VERSION
from app.reviewer import review_outline
from app.evaluator import calculate_metrics


with open("data/sample_cases.json") as file:
    cases = json.load(file)

report = []

for case in cases:

    request = ReviewRequest(**case)

    start = time.perf_counter()

    try:
        result = review_with_ai(request)

        detected_errors = [
            error.model_dump()
            for error in result.errors
        ]

        corrected_request = ReviewRequest(
            source_outline=request.source_outline,
            extracted_outline=result.corrected_outline
        )

        remaining = review_outline(corrected_request)

        expected = {
            (error["type"], error["topic"].strip().casefold())
            for error in case["expected_errors"]
        }

        detected = {
            (error["type"], error["topic"].strip().casefold())
            for error in detected_errors
        }

        report.append({
            "case_id": case["id"],
            "status": "completed",
            "model": MODEL,
            "prompt_version": PROMPT_VERSION,
            "source_outline": request.source_outline,
            "before_outline": request.extracted_outline,
            "after_outline": result.corrected_outline,
            "expected_errors": case["expected_errors"],
            "detected_errors": detected_errors,
            "missed_errors": sorted(expected - detected),
            "false_positives": sorted(detected - expected),
            "metrics": calculate_metrics(
                case["expected_errors"],
                detected_errors
            ),
            "before_expected_errors": len(expected),
            "after_rule_based_flags": remaining.total_errors,
            "correction_matches_source": (
                result.corrected_outline == request.source_outline
            ),
            "latency_seconds": round(
                time.perf_counter() - start, 3
            )
        })

        print(
            case["id"],
            "| Expected errors:", len(expected),
            "| AI detected:", result.total_errors,
            "| Remaining flags:", remaining.total_errors
        )

    except Exception as error:

        report.append({
            "case_id": case["id"],
            "status": "failed",
            "error_type": type(error).__name__
        })

        print(case["id"], "| Evaluation failed")

    Path("results").mkdir(exist_ok=True)

    with open("results/ai_quality_report.json", "w") as file:
        json.dump(report, file, indent=2)

print("\nAI quality report saved successfully.")