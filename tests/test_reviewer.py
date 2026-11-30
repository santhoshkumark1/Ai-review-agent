from app.schemas import ReviewRequest
from app.reviewer import review_outline


def test_missing_topic():
    request = ReviewRequest(
        source_outline=["Fractions", "Decimals"],
        extracted_outline=["Fractions"]
    )

    result = review_outline(request)

    assert result.total_errors == 1
    assert result.errors[0].type == "missing"
    assert result.errors[0].topic == "Decimals"


def test_invented_topic():
    request = ReviewRequest(
        source_outline=["Fractions"],
        extracted_outline=["Fractions", "Algebra"]
    )

    result = review_outline(request)

    assert result.total_errors == 1
    assert result.errors[0].type == "invented"


def test_incorrect_order():
    request = ReviewRequest(
        source_outline=["Nouns", "Verbs"],
        extracted_outline=["Verbs", "Nouns"]
    )

    result = review_outline(request)

    assert result.total_errors == 1
    assert result.errors[0].type == "incorrect_order"


def test_correct_outline():
    request = ReviewRequest(
        source_outline=["Fractions", "Decimals"],
        extracted_outline=["Fractions", "Decimals"]
    )

    result = review_outline(request)

    assert result.total_errors == 0


def test_empty_extracted_outline():
    request = ReviewRequest(
        source_outline=["Fractions", "Decimals"],
        extracted_outline=[]
    )

    result = review_outline(request)

    assert result.total_errors == 2
    assert all(error.type == "missing" for error in result.errors)


def test_case_insensitive_matching():
    request = ReviewRequest(
        source_outline=["Fractions"],
        extracted_outline=["fractions"]
    )

    result = review_outline(request)

    assert result.total_errors == 0


def test_corrected_outline():
    request = ReviewRequest(
        source_outline=["Fractions", "Decimals"],
        extracted_outline=["Algebra"]
    )

    result = review_outline(request)

    assert result.corrected_outline == ["Fractions", "Decimals"]

def _types(result):
    return sorted((error.type, error.topic) for error in result.errors)


def test_punctuation_and_whitespace_are_ignored():
    request = ReviewRequest(
        source_outline=["Intro to fractions"],
        extracted_outline=["Intro  to fractions."]
    )

    assert review_outline(request).total_errors == 0


def test_topic_moved_to_front_flags_only_that_topic():
    request = ReviewRequest(
        source_outline=["A", "B", "C", "D", "E"],
        extracted_outline=["E", "A", "B", "C", "D"]
    )

    assert _types(review_outline(request)) == [("incorrect_order", "E")]


def test_order_tie_flags_later_topic():
    request = ReviewRequest(
        source_outline=["Letters", "Words", "Sentences"],
        extracted_outline=["Letters", "Sentences", "Words"]
    )

    assert _types(review_outline(request)) == [("incorrect_order", "Words")]


def test_duplicate_topic_detected():
    request = ReviewRequest(
        source_outline=["A", "B"],
        extracted_outline=["A", "A", "B"]
    )

    result = review_outline(request)

    assert _types(result) == [("duplicate", "A")]
    assert result.corrected_outline == ["A", "B"]


def test_duplicate_invented_topic_reported_once_as_invented():
    request = ReviewRequest(
        source_outline=["A"],
        extracted_outline=["A", "X", "X"]
    )

    assert _types(review_outline(request)) == [
        ("duplicate", "X"), ("invented", "X")
    ]


def test_correction_is_built_from_extraction_not_copied():
    request = ReviewRequest(
        source_outline=["Fractions", "Decimals", "Percents"],
        extracted_outline=["fractions.", "Percents", "Algebra"]
    )

    result = review_outline(request)

    # Extracted wording is kept, invented removed, missing inserted.
    assert result.corrected_outline == ["fractions.", "Decimals", "Percents"]


def test_correction_reorders_moved_topic():
    request = ReviewRequest(
        source_outline=["A", "B", "C"],
        extracted_outline=["C", "A", "B"]
    )

    assert review_outline(request).corrected_outline == ["A", "B", "C"]
