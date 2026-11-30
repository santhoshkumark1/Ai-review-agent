import json
from pathlib import Path

import requests
import streamlit as st


API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="AI Outline Review Agent",
    page_icon="📚",
    layout="wide"
)

st.title("AI Outline Review Agent")

st.caption(
    "Omnix360 Engineering Take-Home | P2 | "
    "Educational Content Validation"
)

st.markdown(
    "Review extracted instructional outlines, "
    "identify errors and generate corrected content."
)

st.divider()

# Load sample cases
data_path = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "sample_cases.json"
)

with open(data_path, encoding="utf-8") as file:
    cases = json.load(file)

# Sidebar
st.sidebar.header("Review Settings")

mode = st.sidebar.radio(
    "Review method",
    ["Rule-based", "AI-powered"]
)

selected_case = st.sidebar.selectbox(
    "Select a sample",
    ["Custom input"] + [
        case["id"] + " - " + case["subject"]
        for case in cases
    ]
)

source_text = ""
extracted_text = ""

for case in cases:
    label = case["id"] + " - " + case["subject"]

    if selected_case == label:
        source_text = "\n".join(case["source_outline"])
        extracted_text = "\n".join(case["extracted_outline"])

st.sidebar.divider()

st.sidebar.markdown("### Supported Error Types")
st.sidebar.write("• Missing topics")
st.sidebar.write("• Invented topics")
st.sidebar.write("• Incorrect ordering")

st.sidebar.info(
    "Use synthetic or authorized development data only."
)

# Input section
st.subheader("1. Instructional Outlines")

left, right = st.columns(2)

with left:
    source = st.text_area(
        "Original Source Outline",
        value=source_text,
        height=250,
        key=f"source_{selected_case}",
        placeholder="Enter one topic per line..."
    )

with right:
    extracted = st.text_area(
        "Extracted Outline",
        value=extracted_text,
        height=250,
        key=f"extracted_{selected_case}",
        placeholder="Enter one topic per line..."
    )

ai_authorized = False

if mode == "AI-powered":
    ai_authorized = st.checkbox(
        "External API use is authorized for this data"
    )

    st.caption(
        "AI-powered review sends the outlines to "
        "the configured external AI provider."
    )

# Review button
if st.button(
    "Run Outline Review",
    type="primary",
    use_container_width=True
):

    source_outline = [
        line.strip()
        for line in source.splitlines()
        if line.strip()
    ]

    extracted_outline = [
        line.strip()
        for line in extracted.splitlines()
        if line.strip()
    ]

    if not source_outline:
        st.error("Please enter an original source outline.")
        st.stop()

    if mode == "AI-powered" and not ai_authorized:
        st.warning("Confirm external API authorization first.")
        st.stop()

    endpoint = (
        "/review/ai"
        if mode == "AI-powered"
        else "/review"
    )

    payload = {
        "source_outline": source_outline,
        "extracted_outline": extracted_outline
    }

    try:
        with st.spinner("Reviewing instructional outline..."):

            response = requests.post(
                API_URL + endpoint,
                json=payload,
                timeout=90
            )

        if response.status_code != 200:
            try:
                detail = response.json().get("detail", "")
            except ValueError:
                detail = ""

            st.error(
                f"Review failed. HTTP {response.status_code}"
                + (f": {detail}" if isinstance(detail, str) and detail else "")
            )
            st.stop()

        result = response.json()
        errors = result["errors"]

        st.divider()
        st.subheader("2. Review Summary")

        missing = sum(
            error["type"] == "missing"
            for error in errors
        )

        invented = sum(
            error["type"] == "invented"
            for error in errors
        )

        ordering = sum(
            error["type"] == "incorrect_order"
            for error in errors
        )

        duplicates = sum(
            error["type"] == "duplicate"
            for error in errors
        )

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Total Errors", result["total_errors"])
        col2.metric("Missing", missing)
        col3.metric("Invented", invented)
        col4.metric("Ordering", ordering)
        col5.metric("Duplicates", duplicates)

        if result.get("needs_human_review"):
            st.error(
                "The AI response could not be fully validated "
                "against the outlines. Teacher review required."
            )
            for warning in result.get("warnings", []):
                st.caption(warning)

        st.subheader("3. Detected Issues")

        if not errors:
            st.success("No errors detected.")

        for error in errors:
            st.warning(
                f"{error['type'].replace('_', ' ').title()}: "
                f"{error['topic']}"
            )

            st.caption(error["explanation"])

        st.subheader("4. Proposed Corrected Outline")

        for index, topic in enumerate(
            result["corrected_outline"], start=1
        ):
            st.write(f"{index}. {topic}")

        st.info(
            "Review the proposed corrections before approval."
        )

        with st.expander("View Raw JSON Response"):
            st.json(result)

        st.download_button(
            label="Download Review Report",
            data=json.dumps(result, indent=2),
            file_name="review_report.json",
            mime="application/json"
        )

    except requests.exceptions.Timeout:
        st.error("The review request timed out.")

    except requests.exceptions.ConnectionError:
        st.error(
            "Backend unavailable. Please start the FastAPI server."
        )

    except (ValueError, KeyError, TypeError):
        st.error("The backend returned an invalid response.")

    except requests.exceptions.RequestException:
        st.error("Unable to complete the review request.")