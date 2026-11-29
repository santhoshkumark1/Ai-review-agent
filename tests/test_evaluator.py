from app.evaluator import calculate_metrics


def test_perfect_detection():
    expected = [
        {"type": "missing", "topic": "Fractions"}
    ]

    detected = [
        {"type": "missing", "topic": "Fractions"}
    ]

    result = calculate_metrics(expected, detected)

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0


def test_false_positive():
    result = calculate_metrics(
        [],
        [{"type": "invented", "topic": "Algebra"}]
    )

    assert result["false_positives"] == 1


def test_false_negative():
    result = calculate_metrics(
        [{"type": "missing", "topic": "Fractions"}],
        []
    )

    assert result["false_negatives"] == 1


def test_no_errors():
    result = calculate_metrics([], [])

    assert result["true_positives"] == 0
    assert result["false_positives"] == 0
    assert result["false_negatives"] == 0


def test_partial_detection():
    expected = [
        {"type": "missing", "topic": "Fractions"},
        {"type": "missing", "topic": "Decimals"}
    ]

    detected = [
        {"type": "missing", "topic": "Fractions"}
    ]

    result = calculate_metrics(expected, detected)

    assert result["precision"] == 1.0
    assert result["recall"] == 0.5
    assert result["f1_score"] == 0.6667