# ArcVault AI Triage Pipeline

## Project Overview
ArcVault is a fictional B2B SaaS company. This pipeline automates the intake and triage of inbound customer support messages.
The pipeline automatically classifies, enriches, routes, and escalates inbound customer messages using the Groq API.

## What This Project Does
A message arrives → Groq LLM reads it → assigns category, priority, confidence score → extracts key entities → routing logic decides which team gets it → saves a clean JSON record → flags urgent ones for human escalation.

## Tech Stack
- **Language**: Python 3.10+
- **LLM**: Groq API (llama-3.3-70b-versatile) via groq Python SDK
- **Output**: JSON file (output/results.json)
- **Deployment**: Run locally, pushed to GitHub

## Why Groq
- Free tier, no credit card required
- Listed in the assessment's recommended tools
- Llama 3.3 70B handles structured JSON classification reliably
- Low latency — fast enough for a clear Loom demo

## Project Structure
```
arcvault-triage/
├── CLAUDE.md            # This file — Claude Code reads this
├── README.md            # Architecture write-up for submission (1-2 pages)
├── prompts.md           # All prompts documented with reasoning
├── .env                 # API keys — NEVER commit this
├── .env.example         # Safe template to commit
├── requirements.txt     # groq, python-dotenv
├── pipeline.py          # Entry point — runs all 5 messages end to end
├── classifier.py        # Calls Groq API — classification + enrichment
├── router.py            # Routing and escalation logic (no AI, pure logic)
├── prompts.py           # All prompt strings live here and nowhere else
├── sample_inputs.py     # The 5 test messages as a Python list
└── output/
    └── results.json     # Final output — all 5 records fully enriched
```

## Environment Variables
```
GROQ_API_KEY=your_key_here
```

## The 5 Test Messages
```
1. Email          - 403 error after last Tuesday's update. Account: arcvault.io/user/jsmith
2. Web Form       - Feature request: bulk export for audit logs
3. Support Portal - Invoice #8821 charged $1,240 vs contract rate of $980/month
4. Email          - How to set up SSO with Okta
5. Web Form       - Dashboard down for multiple users since 2pm EST
```

## Classification Categories (exactly these, no variations)
- Bug Report
- Feature Request
- Billing Issue
- Technical Question
- Incident/Outage

## Priority Levels
- Low
- Medium
- High

## Routing Logic
| Category           | Queue             |
|--------------------|-------------------|
| Bug Report         | Engineering       |
| Incident/Outage    | Engineering       |
| Feature Request    | Product           |
| Billing Issue      | Billing           |
| Technical Question | IT/Security       |
| Confidence < 70%   | Triage (fallback) |

## Escalation Criteria
Flag for human review if ANY of the following are true:
- Confidence score < 0.70
- Message contains: "outage", "down for all users", "multiple users affected"
- Billing discrepancy > $500
- Message contains: "urgent", "critical", "production down"

## Output JSON Schema
Every record must have exactly these fields:
```json
{
  "id": 1,
  "source": "Email",
  "raw_message": "...",
  "category": "Bug Report",
  "priority": "High",
  "confidence_score": 0.95,
  "core_issue": "One sentence describing the problem.",
  "extracted_entities": {
    "account_id": "arcvault.io/user/jsmith",
    "invoice_number": null,
    "error_code": "403",
    "other": []
  },
  "urgency_signal": "High — login is broken for a named user post-update",
  "routing_queue": "Engineering",
  "escalation_flag": false,
  "escalation_reason": null,
  "summary": "2-3 sentence human-readable summary for the receiving team.",
  "processed_at": "2026-05-12T10:00:00Z"
}
```

## Coding Guidelines
- Each file has one job — don't mix concerns
- All prompt strings live in prompts.py only — never hardcode elsewhere
- Every function needs a short docstring
- Use clear variable names — the Valsoft team will read this code
- Always parse and validate the LLM's JSON response before saving
- If API call fails, log the error clearly and continue to next message
- Print progress to terminal for each message so the Loom demo is clear
- The JSON cleaning function in classifier.py is required — do not remove it. It strips trailing commas from LLM responses before parsing.

## LLM Rules
- Model: llama-3.3-70b-versatile
- Temperature: 0 — for consistency and reproducibility
- One API call per message — return classification + enrichment + summary together
- Tell the model to respond in raw JSON only — no explanation, no markdown code fences
- Validate the response is parseable JSON before saving

## Install & Run
```bash
pip install groq python-dotenv
python pipeline.py
# Results saved to output/results.json
```

## Submission Checklist
- [ ] pipeline.py runs cleanly on all 5 messages with no errors
- [ ] output/results.json has all 5 records with every field populated
- [ ] prompts.md documents each prompt with reasoning
- [ ] README.md is the architecture write-up (1-2 pages)
- [ ] GitHub repo is public
- [ ] Loom recording shows full pipeline running
