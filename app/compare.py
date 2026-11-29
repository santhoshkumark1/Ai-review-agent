import json
import argparse
import time
from pathlib import Path

from app.evaluator import evaluate_dataset
from app.reviewer import review_outline
from app.ai_reviewer import review_with_ai


def summarize_results(results):

    tp = sum(
        case["metrics"]["true_positives"]
        for case in results
    )

    fp = sum(
        case["metrics"]["false_positives"]
        for case in results
    )

    fn = sum(
        case["metrics"]["false_negatives"]
        for case in results
    )

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    exact_matches = sum(
        case["exact_error_match"]
        for case in results
    )

    return {
        "total_cases": len(results),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "exact_matches": exact_matches,
        "case_accuracy": round(
            exact_matches / len(results), 4
        ) if results else 0
    }


def run_evaluation(reviewer):

    start = time.perf_counter()

    results = evaluate_dataset(
        "data/sample_cases.json",
        reviewer=reviewer
    )

    summary = summarize_results(results)

    summary["execution_time_seconds"] = round(
        time.perf_counter() - start, 4
    )

    return {
        "summary": summary,
        "cases": results
    }


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--ai",
        action="store_true",
        help="Run authorized external AI evaluation"
    )

    args = parser.parse_args()

    report = {
        "dataset": "Synthetic evaluation dataset",
        "baseline": run_evaluation(review_outline)
    }

    if args.ai:
        try:
            report["ai"] = run_evaluation(review_with_ai)

        except Exception as error:
            report["ai_status"] = "Evaluation failed"
            report["error_type"] = type(error).__name__

    else:
        report["ai_status"] = "Not evaluated"

    Path("results").mkdir(exist_ok=True)

    with open("results/comparison_report.json", "w") as file:
        json.dump(report, file, indent=2)

    print(json.dumps(report, indent=2))

    print("\nComparison report saved successfully.")