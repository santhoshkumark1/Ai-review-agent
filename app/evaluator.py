import json

from app.schemas import ReviewRequest
from app.reviewer import review_outline


def calculate_metrics(expected_errors, detected_errors):

    expected = {
        (error["type"], error["topic"].strip().casefold())
        for error in expected_errors
    }

    detected = {
        (error["type"], error["topic"].strip().casefold())
        for error in detected_errors
    }

    true_positives = len(expected & detected)
    false_positives = len(detected - expected)
    false_negatives = len(expected - detected)

    precision = (
        true_positives / (true_positives + false_positives)
        if true_positives + false_positives > 0 else 0
    )

    recall = (
        true_positives / (true_positives + false_negatives)
        if true_positives + false_negatives > 0 else 0
    )

    f1_score = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0 else 0
    )

    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1_score, 4)
    }


def evaluate_dataset(file_path, reviewer=review_outline):

    with open(file_path, encoding="utf-8") as file:
        cases = json.load(file)

    results = []

    for case in cases:

        request = ReviewRequest(
            source_outline=case["source_outline"],
            extracted_outline=case["extracted_outline"]
        )

        response = reviewer(request)

        detected_errors = [
            error.model_dump()
            for error in response.errors
        ]

        metrics = calculate_metrics(
            case["expected_errors"],
            detected_errors
        )

        results.append({
            "case_id": case["id"],
            "subject": case["subject"],
            "expected_errors": len(case["expected_errors"]),
            "detected_errors": response.total_errors,
            "metrics": metrics,
            "exact_error_match": (
                metrics["false_positives"] == 0
                and metrics["false_negatives"] == 0
            ),
            "correction_matches_source": (
                response.corrected_outline == request.source_outline
            )
        })

    return results


if __name__ == "__main__":

    results = evaluate_dataset("data/sample_cases.json")

    print(json.dumps(results, indent=2))

    with open("results/baseline_results.json", "w") as file:
        json.dump(results, file, indent=2)

    print("\nEvaluation results saved successfully.")