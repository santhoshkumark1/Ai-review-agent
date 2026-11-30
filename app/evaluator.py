import json

from app.schemas import ReviewRequest, ReviewError
from app.reviewer import review_outline, detect_errors, apply_corrections, normalize


def _error_keys(errors):
    return {
        (error["type"], normalize(error["topic"]))
        for error in errors
    }


def calculate_metrics(expected_errors, detected_errors):

    expected = _error_keys(expected_errors)
    detected = _error_keys(detected_errors)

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


def reference_outline(case):
    """Gold corrected outline: the extracted outline with the labelled
    errors applied. Labelled paraphrases are kept in their extracted
    wording, so this is not simply a copy of the source."""
    labelled = [
        ReviewError(type=e["type"], topic=e["topic"], explanation="label")
        for e in case["expected_errors"]
    ]

    return apply_corrections(
        case["source_outline"],
        case["extracted_outline"],
        labelled
    )


def outline_error_count(outline, reference):
    """Number of differences between an outline and the gold reference,
    counted as missing, invented, duplicate and misordered items."""
    return len(detect_errors(reference, outline)) if reference else len(outline)


def evaluate_case(case, response):
    request = ReviewRequest(
        source_outline=case["source_outline"],
        extracted_outline=case["extracted_outline"]
    )

    detected_errors = [error.model_dump() for error in response.errors]

    metrics = calculate_metrics(case["expected_errors"], detected_errors)

    reference = reference_outline(case)

    expected = _error_keys(case["expected_errors"])
    detected = _error_keys(detected_errors)

    return {
        "case_id": case["id"],
        "subject": case["subject"],
        "expected_errors": len(case["expected_errors"]),
        "detected_errors": response.total_errors,
        "missed_errors": sorted(expected - detected),
        "false_positive_errors": sorted(detected - expected),
        "metrics": metrics,
        "exact_error_match": (
            metrics["false_positives"] == 0
            and metrics["false_negatives"] == 0
        ),
        "before_outline": request.extracted_outline,
        "after_outline": response.corrected_outline,
        "reference_outline": reference,
        "before_quality_errors": outline_error_count(
            request.extracted_outline, reference
        ),
        "after_quality_errors": outline_error_count(
            response.corrected_outline, reference
        ),
        "needs_human_review": response.needs_human_review,
        "attempts": response.attempts,
        "token_usage": response.token_usage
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

        try:
            response = reviewer(request)
        except Exception as error:
            results.append({
                "case_id": case["id"],
                "subject": case["subject"],
                "category": case.get("category", "original"),
                "status": "failed",
                "error_type": type(error).__name__
            })
            continue

        result = evaluate_case(case, response)
        result["category"] = case.get("category", "original")
        result["status"] = "completed"
        results.append(result)

    return results


if __name__ == "__main__":

    results = evaluate_dataset("data/sample_cases.json")

    print(json.dumps(results, indent=2))

    with open("results/baseline_results.json", "w") as file:
        json.dump(results, file, indent=2)

    print("\nEvaluation results saved successfully.")
