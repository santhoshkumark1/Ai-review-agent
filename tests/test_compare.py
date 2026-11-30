from app.compare import summarize_results, summarize_by_category


def _case(category, tp, fp, fn, before, after):
    return {
        "category": category,
        "status": "completed",
        "metrics": {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn
        },
        "exact_error_match": fp == 0 and fn == 0,
        "before_quality_errors": before,
        "after_quality_errors": after
    }


def test_summary_counts_failed_cases_separately():
    results = [
        _case("original", 2, 0, 0, 2, 0),
        {"case_id": "x", "category": "original", "status": "failed"}
    ]

    summary = summarize_results(results)

    assert summary["completed_cases"] == 1
    assert summary["failed_cases"] == 1
    assert summary["case_accuracy"] == 0.5


def test_summary_split_by_category():
    results = [
        _case("original", 2, 0, 0, 2, 0),
        _case("ocr_messy", 1, 4, 0, 1, 2),
        _case("ocr_messy", 1, 0, 0, 1, 0)
    ]

    by_category = summarize_by_category(results)

    assert set(by_category) == {"original", "ocr_messy"}
    assert by_category["original"]["precision"] == 1.0
    assert by_category["ocr_messy"]["false_positives"] == 4
    assert by_category["ocr_messy"]["total_cases"] == 2
    assert by_category["ocr_messy"]["cases_worsened"] == 1
