from app.schemas import ReviewRequest, ReviewError, ReviewResponse


def normalize(topic):
    return topic.strip().casefold()


def review_outline(request: ReviewRequest) -> ReviewResponse:

    source = request.source_outline
    extracted = request.extracted_outline

    source_normalized = [normalize(topic) for topic in source]
    extracted_normalized = [normalize(topic) for topic in extracted]

    errors = []

    # 1. Detect missing topics
    for topic in source:
        if normalize(topic) not in extracted_normalized:
            errors.append(
                ReviewError(
                    type="missing",
                    topic=topic,
                    explanation="Topic is missing from the extracted outline."
                )
            )

    # 2. Detect invented topics
    for topic in extracted:
        if normalize(topic) not in source_normalized:
            errors.append(
                ReviewError(
                    type="invented",
                    topic=topic,
                    explanation="Topic is not present in the original source."
                )
            )

    # 3. Detect incorrect ordering
    highest_position = -1

    for topic in extracted:
        normalized_topic = normalize(topic)

        if normalized_topic in source_normalized:
            position = source_normalized.index(normalized_topic)

            if position < highest_position:
                errors.append(
                    ReviewError(
                        type="incorrect_order",
                        topic=topic,
                        explanation="Topic appears in an incorrect order."
                    )
                )

            highest_position = max(highest_position, position)

    # 4. Restore the original outline
    corrected_outline = source.copy()

    return ReviewResponse(
        errors=errors,
        corrected_outline=corrected_outline,
        total_errors=len(errors)
    )