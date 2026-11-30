from app.schemas import ReviewError
from app.reviewer import apply_corrections
from app.evaluator import reference_outline, outline_error_count


def err(type_, topic):
    return ReviewError(type=type_, topic=topic, explanation="test")


def test_undetected_error_remains_after_correction():
    corrected = apply_corrections(
        ["A", "B"], ["A", "X", "B"], errors=[]
    )

    assert corrected == ["A", "X", "B"]


def test_false_positive_removes_valid_paraphrase():
    corrected = apply_corrections(
        ["Intro to plants"], ["Basics of plants"],
        [err("invented", "Basics of plants")]
    )

    assert corrected == []


def test_correction_never_adds_unknown_content():
    corrected = apply_corrections(
        ["A", "B"], ["A"],
        [err("missing", "Z"), err("missing", "B")]
    )

    assert corrected == ["A", "B"]


def test_reference_keeps_labelled_paraphrase():
    case = {
        "source_outline": ["Ancient civilizations", "Middle Ages"],
        "extracted_outline": ["Early civilizations", "Space"],
        "expected_errors": [
            {"type": "missing", "topic": "Middle Ages"},
            {"type": "invented", "topic": "Space"}
        ]
    }

    assert reference_outline(case) == ["Early civilizations", "Middle Ages"]


def test_outline_error_count_before_and_after():
    reference = ["A", "B", "C"]

    assert outline_error_count(["A", "C", "X"], reference) == 2
    assert outline_error_count(["A", "B", "C"], reference) == 0
