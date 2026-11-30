import re
import unicodedata

from app.schemas import ReviewRequest, ReviewError, ReviewResponse


def normalize(topic):
    """Normalize case, punctuation and whitespace for exact matching.

    "Intro to fractions." and "intro  to fractions" compare equal.
    Paraphrases ("Basics of fractions") are intentionally NOT matched:
    that is a semantic judgement left to the AI reviewer.
    """
    topic = unicodedata.normalize("NFKC", topic).casefold()
    topic = re.sub(r"[^\w\s]", " ", topic)
    return " ".join(topic.split())


def _source_positions(source):
    positions = {}

    for index, topic in enumerate(source):
        positions.setdefault(normalize(topic), index)

    return positions


def _ordered_keep_set(positions):
    """Return indices of the longest increasing subsequence of positions.

    Topics outside this subsequence are the smallest set that must move
    to restore source order. When several subsequences have the same
    length, earlier items are kept, so the later, out-of-place item is
    the one reported (e.g. Letters, Sentences, Words -> flag "Words").
    """
    n = len(positions)

    if n == 0:
        return set()

    # suffix[i] = length of the longest increasing run starting at i.
    suffix = [1] * n

    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n):
            if positions[j] > positions[i]:
                suffix[i] = max(suffix[i], suffix[j] + 1)

    remaining = max(suffix)
    keep = set()
    last_position = -1

    for i in range(n):
        if (
            remaining > 0
            and positions[i] > last_position
            and suffix[i] == remaining
        ):
            keep.add(i)
            last_position = positions[i]
            remaining -= 1

    return keep


def detect_errors(source, extracted):

    positions = _source_positions(source)
    extracted_keys = {normalize(topic) for topic in extracted}

    errors = []

    # 1. Missing: source topics with no exact (normalized) match.
    reported_missing = set()

    for topic in source:
        key = normalize(topic)

        if key not in extracted_keys and key not in reported_missing:
            reported_missing.add(key)
            errors.append(
                ReviewError(
                    type="missing",
                    topic=topic,
                    explanation="Topic is missing from the extracted outline."
                )
            )

    # 2. Invented and duplicate topics.
    seen = set()
    matched = []  # (extracted topic, source position), first occurrences

    for topic in extracted:
        key = normalize(topic)

        if key in seen:
            errors.append(
                ReviewError(
                    type="duplicate",
                    topic=topic,
                    explanation="Topic appears more than once in the "
                                "extracted outline."
                )
            )
            continue

        seen.add(key)

        if key in positions:
            matched.append((topic, positions[key]))
        else:
            errors.append(
                ReviewError(
                    type="invented",
                    topic=topic,
                    explanation="Topic is not present in the original source."
                )
            )

    # 3. Incorrect order: minimal set of moved topics.
    keep = _ordered_keep_set([position for _, position in matched])

    for index, (topic, _) in enumerate(matched):
        if index not in keep:
            errors.append(
                ReviewError(
                    type="incorrect_order",
                    topic=topic,
                    explanation="Topic appears in an incorrect order."
                )
            )

    return errors


def apply_corrections(source, extracted, errors):
    """Build a corrected outline by applying reported errors to the
    extracted outline.

    The result depends on what the reviewer detected: undetected errors
    stay in the outline, and false positives cause unnecessary edits.
    Only topics from the extracted outline or the source can appear,
    so the correction never introduces new content.
    """
    positions = _source_positions(source)

    flagged = {}

    for error in errors:
        flagged.setdefault(error.type, set()).add(normalize(error.topic))

    invented = flagged.get("invented", set())
    duplicates = flagged.get("duplicate", set())
    moved = flagged.get("incorrect_order", set())

    kept = []
    to_insert = []
    seen = set()

    for topic in extracted:
        key = normalize(topic)

        if key in invented:
            continue

        if key in seen and key in duplicates:
            continue

        seen.add(key)

        if key in moved and key in positions:
            to_insert.append((positions[key], topic))
        else:
            kept.append(topic)

    present = {normalize(topic) for topic in kept}
    present.update(normalize(topic) for _, topic in to_insert)

    for key in flagged.get("missing", set()):
        if key in positions and key not in present:
            to_insert.append((positions[key], source[positions[key]]))
            present.add(key)

    corrected = list(kept)

    for position, topic in sorted(to_insert):
        insert_at = len(corrected)

        for index, existing in enumerate(corrected):
            existing_position = positions.get(normalize(existing))

            if existing_position is not None and existing_position > position:
                insert_at = index
                break

        corrected.insert(insert_at, topic)

    return corrected


def review_outline(request: ReviewRequest) -> ReviewResponse:

    source = request.source_outline
    extracted = request.extracted_outline

    errors = detect_errors(source, extracted)

    return ReviewResponse(
        errors=errors,
        corrected_outline=apply_corrections(source, extracted, errors),
        total_errors=len(errors),
        reviewer="rule_based"
    )
