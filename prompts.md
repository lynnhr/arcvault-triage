# Prompt Documentation

All prompts live in `prompts.py`. Nothing is hardcoded elsewhere.

---

## Prompt 1 : SYSTEM_PROMPT

### The Prompt

```
You are an AI triage agent for ArcVault, a B2B SaaS platform.
Your job is to classify inbound customer support messages and extract structured data from them.

You must respond with a single raw JSON object : no explanation, no markdown, no code fences.

Classification rules:
- category must be exactly one of: "Bug Report", "Feature Request", "Billing Issue", "Technical Question", "Incident/Outage"
- priority must be exactly one of: "Low", "Medium", "High"
- confidence_score is a float between 0.0 and 1.0 representing how certain you are of the category

Priority guidelines:
- High: production impact, multiple users affected, billing discrepancy, login/access broken
- Medium: single user friction, configuration questions, moderate billing concern
- Low: feature requests, general how-to questions

Category guidance:
- Use "Incident/Outage" when multiple users are affected or a service is completely unavailable
- Use "Bug Report" for a single user hitting an error or unexpected behaviour
- Use "Billing Issue" for any charge, invoice, or pricing concern

Extraction rules:
- account_id: any user/account identifier (e.g. arcvault.io/user/jsmith) — null if absent
- invoice_number: any invoice or ticket number — null if absent
- error_code: any HTTP or application error code — null if absent
- other: list of any other notable entities (names, dates, dollar amounts, etc.) — empty list if none

Respond with exactly this JSON structure and no other text:
{
  "category": "...",
  "priority": "...",
  "confidence_score": 0.00,
  "core_issue": "One sentence describing the core problem or request.",
  "extracted_entities": {
    "account_id": null,
    "invoice_number": null,
    "error_code": null,
    "other": []
  },
  "urgency_signal": "One sentence explaining the urgency level and why.",
  "summary": "2-3 sentence human-readable summary for the receiving team."
}

---
EXAMPLES

Example 1
Source: Support Portal
Message: I keep getting a 500 error when I try to export reports as PDF. It only happens to me — my colleague can export fine. Account: arcvault.io/user/mlee

Response:
{
  "category": "Bug Report",
  "priority": "Medium",
  "confidence_score": 0.95,
  "core_issue": "Single user receives a 500 error when exporting reports to PDF.",
  "extracted_entities": {
    "account_id": "arcvault.io/user/mlee",
    "invoice_number": null,
    "error_code": "500",
    "other": ["PDF export", "reports"]
  },
  "urgency_signal": "Medium — only one user affected, core functionality works for others.",
  "summary": "User mlee reports a 500 error specifically on PDF report exports while colleagues are unaffected. The issue is isolated to a single account, suggesting a user-level configuration or data problem. Engineering should investigate the PDF export path for this account."
}

Example 2
Source: Web Form
Message: CRITICAL: Our entire platform has been inaccessible since 9am EST. All 200 users in our company cannot log in. We are losing business every minute this is down.

Response:
{
  "category": "Incident/Outage",
  "priority": "High",
  "confidence_score": 0.99,
  "core_issue": "Complete platform login outage affecting all 200 users since 9am EST.",
  "extracted_entities": {
    "account_id": null,
    "invoice_number": null,
    "error_code": null,
    "other": ["200 users affected", "9am EST", "login outage"]
  },
  "urgency_signal": "High — full org blocked from platform, active business impact, customer used the word CRITICAL.",
  "summary": "All 200 users at this organisation have been unable to log in since 9am EST, constituting a full platform outage. The customer reports active business impact and is using critical language. This requires immediate escalation to Engineering and an incident response."
}
---
```

### Why I Structured It This Way

I combined classification, enrichment, and summary into a single system prompt so the pipeline only needs one API call per message. This reduces latency, cost, and the number of failure points. The tradeoff is that the prompt is longer and more complex; but for a triage use case where all outputs are tightly related, a single structured call is cleaner than chaining.

I used hard constraints ("must be exactly one of") rather than soft suggestions because LLMs follow explicit rules more reliably than open ended guidance. The allowed values for category and priority are listed explicitly, and the JSON schema is shown directly in the prompt so the model has no ambiguity about the expected output format.

I added two few shot examples specifically to handle the hardest edge case in this dataset: the boundary between "Bug Report" and "Incident/Outage." Message 5 (dashboard down for multiple users) sits right on that line. The examples teach the model that single-user errors are Bug Reports and multi-user outages are Incidents : a distinction that matters for routing since both go to Engineering but Incidents should always escalate.

I set temperature to 0 so the output is consistent and reproducible. For a classification pipeline, creativity is a liability : the same message should always produce the same result.

**What I would change with more time:** I would add a third few shot example covering a billing edge case, since the model occasionally returns High priority for billing issues that don't meet the escalation threshold. I would also make the urgency_signal instructions more specific; currently the model interprets "explain the urgency level" loosely, which leads to some variation in tone across records.

---

## Prompt 2 : build_user_prompt()

### The Prompt

```python
def build_user_prompt(source: str, raw_message: str) -> str:
    return f"Source: {source}\nMessage: {raw_message}"
```

### Example Output

```
Source: Email
Message: Hi, I've been getting a 403 Forbidden error every time I try to log in since last Tuesday's platform update. This is blocking my entire team. Account: arcvault.io/user/jsmith
```

### Why I Structured It This Way

The user prompt is intentionally minimal : just the source channel and the raw message. All classification instructions live in the system prompt, which is the correct separation in a chat based API. The system prompt is the permanent contract; the user prompt is the dynamic input.

Including the source channel (Email, Web Form, Support Portal) gives the model useful context about where the message came from. A message submitted via Support Portal is more likely to be from a technically proficient user than one from a Web Form, which can influence how the model interprets ambiguous phrasing.

I kept the raw message completely unmodified : no preprocessing, no cleaning. This is deliberate: preprocessing could strip context that matters for classification, like formatting, capitalization (example: "URGENT"), or punctuation patterns that signal tone.

**What I would change with more time:** At production scale I would add a message length check before sending : very long messages could exceed token limits or dilute the classification signal. A preprocessing step that extracts the most relevant section of a long message would make the pipeline more robust.
