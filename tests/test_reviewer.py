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