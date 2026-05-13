"""Routing and escalation logic. Pure Python — no AI calls."""

import re

CATEGORY_QUEUE = {
    "Bug Report": "Engineering",
    "Incident/Outage": "Engineering",
    "Feature Request": "Product",
    "Billing Issue": "Billing",
    "Technical Question": "IT/Security",
}

ESCALATION_KEYWORDS = [
    "outage",
    "down for all users",
    "multiple users affected",
    "urgent",
    "critical",
    "production down",
]

CONFIDENCE_THRESHOLD = 0.70
BILLING_ESCALATION_THRESHOLD = 500.0


def get_routing_queue(category: str, confidence_score: float) -> str:
    """Return the queue name for a classified message.

    Falls back to 'Triage' when confidence is below the threshold.
    """
    if confidence_score < CONFIDENCE_THRESHOLD:
        return "Triage"
    return CATEGORY_QUEUE.get(category, "Triage")


def get_escalation(category: str, confidence_score: float, raw_message: str) -> tuple[bool, str | None]:
    """Return (escalation_flag, escalation_reason) for a message.

    Checks all escalation criteria and returns the first reason that applies,
    or (False, None) if none apply.
    """
    if confidence_score < CONFIDENCE_THRESHOLD:
        return True, f"Low confidence score ({confidence_score:.2f}) — needs human review"

    lowered = raw_message.lower()
    for keyword in ESCALATION_KEYWORDS:
        if keyword in lowered:
            return True, f"Escalation keyword detected: '{keyword}'"

    if category == "Billing Issue":
        discrepancy = _detect_billing_discrepancy(raw_message)
        if discrepancy is not None and discrepancy > BILLING_ESCALATION_THRESHOLD:
            return True, f"Billing discrepancy of ${discrepancy:,.2f} exceeds ${BILLING_ESCALATION_THRESHOLD:,.0f} threshold"

    return False, None


def _detect_billing_discrepancy(raw_message: str) -> float | None:
    """Extract dollar amounts and return the difference between the two largest.

    Sorting and taking the top two excludes any explicitly stated discrepancy amount,
    which is always smaller than both the charged and contract figures.
    Returns None if fewer than two amounts are found.
    """
    amounts = sorted(
        [float(m.replace(",", "")) for m in re.findall(r"\$([0-9,]+(?:\.[0-9]{1,2})?)", raw_message)],
        reverse=True,
    )
    if len(amounts) < 2:
        return None
    return amounts[0] - amounts[1]
