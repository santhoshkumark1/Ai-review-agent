import json
import argparse
import time
from pathlib import Path

from app.evaluator import evaluate_dataset
from app.reviewer import review_outline


def summarize_results(results):

    completed = [c for c in results if c.get("status", "completed") == "completed"]

    tp = sum(c["metrics"]["true_positives"] for c in completed)
    fp = sum(c["metrics"]["false_positives"] for c in completed)
    fn = sum(c["metrics"]["false_negatives"] for c in completed)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    exact_matches = sum(c["exact_error_match"] for c in completed)

    before = sum(c.get("before_quality_errors", 0) for c in completed)
    after = sum(c.get("after_quality_errors", 0) for c in completed)

    total_tokens = sum(
        (c.get("token_usage") or {}).get("total_tokens", 0)
        for c in completed
    )

    return {
        "total_cases": len(results),
        "completed_cases": len(completed),
        "failed_cases": len(results) - len(completed),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "exact_matches": exact_matches,
        "case_accuracy": round(
            exact_matches / len(results), 4
        ) if results else 0,
        "before_quality_errors": before,
        "after_quality_errors": after,
        "cases_improved": sum(
            c["after_quality_errors"] < c["before_quality_errors"]
            for c in completed
        ),
        "cases_worsened": sum(
            c["after_quality_errors"] > c["before_quality_errors"]
            for c in completed
        ),
        "needs_human_review": sum(
            bool(c.get("needs_human_review")) for c in completed
        ),
        "total_tokens": total_tokens
    }


def summarize_by_category(results):

    categories = sorted({c.get("category", "original") for c in results})

    return {
        category: summarize_results([
            c for c in results
            if c.get("category", "original") == category
        ])
        for category in categories
    }


def run_evaluation(reviewer, dataset):

    start = time.perf_counter()

    results = evaluate_dataset(dataset, reviewer=reviewer)

    summary = summarize_results(results)

    summary["by_category"] = summarize_by_category(results)

    summary["execution_time_seconds"] = round(
        time.perf_counter() - start, 4
    )

    return {
        "summary": summary,
        "cases": results
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--ai",
        action="store_true",
        help="Also run the AI reviewer (calls the OpenAI API)"
    )

    parser.add_argument(
        "--dataset",
        default="data/sample_cases.json",
        help="Path to a labelled dataset"
    )

    parser.add_argument(
        "--output",
        default="results/comparison_report.json",
        help="Where to write the report"
    )

    args = parser.parse_args()

    report = {
        "dataset": args.dataset,
        "baseline": run_evaluation(review_outline, args.dataset)
    }

    if args.ai:
        from app.ai_reviewer import review_with_ai, MODEL, PROMPT_VERSION

        report["ai_model"] = MODEL
        report["ai_prompt_version"] = PROMPT_VERSION
        report["ai"] = run_evaluation(review_with_ai, args.dataset)
    else:
        report["ai_status"] = "Not evaluated"

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    with open(args.output, "w") as file:
        json.dump(report, file, indent=2)

    print(json.dumps(
        {k: v["summary"] for k, v in report.items()
         if isinstance(v, dict) and "summary" in v},
        indent=2
    ))

    print(f"\nReport saved to {args.output}")


if __name__ == "__main__":
    main()
