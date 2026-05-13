"""Calls the Groq API to classify and enrich a single inbound message."""

import json
import logging
import re
from groq import Groq
from prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)

MODEL = "llama-3.3-70b-versatile"
TEMPERATURE = 0

REQUIRED_FIELDS = {
    "category",
    "priority",
    "confidence_score",
    "core_issue",
    "extracted_entities",
    "urgency_signal",
    "summary",
}

VALID_CATEGORIES = {
    "Bug Report",
    "Feature Request",
    "Billing Issue",
    "Technical Question",
    "Incident/Outage",
}

VALID_PRIORITIES = {"Low", "Medium", "High"}


def classify(client: Groq, message: dict) -> dict:
    """Call Groq to classify and enrich a message. Returns the parsed LLM response.

    Raises ValueError if the response is missing required fields or contains invalid values.
    """
    user_prompt = build_user_prompt(message["source"], message["raw_message"])

    response = client.chat.completions.create(
        model=MODEL,
        temperature=TEMPERATURE,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )

    choice = response.choices[0]
    if choice.finish_reason == "length":
        raise ValueError(
            f"LLM response for message {message['id']} was cut off (finish_reason=length). "
            "The model hit a token limit before completing the JSON."
        )

    raw_text = _clean(choice.message.content)

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned non-JSON response: {e}\nRaw output: {raw_text}") from e

    _validate(result, message["id"])
    return result


def _clean(raw: str) -> str:
    """Normalize a raw LLM response to valid JSON.

    Handles markdown fences, preamble text, and trailing commas.
    """
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return text


def _validate(result: dict, message_id: int) -> None:
    """Raise ValueError if the LLM response is missing fields or has invalid values."""
    missing = REQUIRED_FIELDS - result.keys()
    if missing:
        raise ValueError(f"Message {message_id}: LLM response missing fields: {missing}")

    if result["category"] not in VALID_CATEGORIES:
        raise ValueError(
            f"Message {message_id}: invalid category '{result['category']}'. "
            f"Must be one of: {VALID_CATEGORIES}"
        )

    if result["priority"] not in VALID_PRIORITIES:
        raise ValueError(
            f"Message {message_id}: invalid priority '{result['priority']}'. "
            f"Must be one of: {VALID_PRIORITIES}"
        )

    score = result["confidence_score"]
    if not isinstance(score, (int, float)) or not (0.0 <= score <= 1.0):
        raise ValueError(
            f"Message {message_id}: confidence_score must be a float between 0 and 1, got {score!r}"
        )

    entities = result.get("extracted_entities", {})
    for field in ("account_id", "invoice_number", "error_code", "other"):
        if field not in entities:
            raise ValueError(
                f"Message {message_id}: extracted_entities missing field '{field}'"
            )
