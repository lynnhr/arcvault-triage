# ArcVault AI Triage Pipeline

**Author:** Lynn Haydar  
**Stack:** Python 3.10+, Groq API (llama-3.3-70b-versatile)

---

## Deliverables

- `output/results.json` : structured output for all 5 messages
- `prompts.md` : prompt documentation with reasoning
- `README.md` : this file, architecture write-up
- Loom recording : https://www.loom.com/share/61259d4455ff4db8a9509c3b348e6892

---

## What This Is

ArcVault is a fictional B2B SaaS company that receives unstructured customer messages daily (via email, web form, and support portal). This pipeline automates the intake and triage of those messages: classifying them, extracting key details, routing them to the right team, and flagging urgent ones for human review.

The pipeline processes all 5 sample inputs end to end and writes a structured JSON record for each one to `output/results.json`.

---

## System Design

The pipeline is built as a linear sequence of discrete steps, each handled by a dedicated file:

```
sample_inputs.py → pipeline.py → classifier.py → router.py → output/results.json
                                      ↑
                                 prompts.py
```

- `sample_inputs.py` holds the 5 test messages as a Python list
- `pipeline.py` is the entry point : it orchestrates the full flow
- `classifier.py` makes a single Groq API call per message and validates the response
- `prompts.py` holds all prompt strings : nothing is hardcoded elsewhere
- `router.py` handles routing and escalation with pure Python logic, no AI
- `output/results.json` is the final structured output

State is held in memory during the run and written to disk at the end. There is no database : the JSON file is the persistent record.

---

## AI Tools Used

I used Claude (claude.ai) as a thought partner throughout this project : to validate architecture decisions, understand tradeoffs between approaches, and stress test my prompt design. I used Claude Code to accelerate implementation inside VS Code.

Every decision in this codebase : the file structure, the single-call prompt design, the separation of routing logic from AI logic, the escalation criteria; I made deliberately and can defend. The AI tools helped me move faster and think more clearly, not replace my judgment.

Three specific moments where I overruled Claude Code:

- **Wrong build order:** Claude Code wanted to create `router.py` before `classifier.py`. I redirected it —> you can't design routing logic before you know what the classifier returns.
- **Removing few shot examples:** Claude Code suggested removing the examples from `prompts.py` to simplify it. I kept them —> few-shot examples are a core prompt engineering technique and removing them would hurt classification accuracy on edge cases.
- **The JSON cleaning function:** Claude Code twice removed the cleaning function from `classifier.py` when making edits, which broke the pipeline. I caught it both times by reading the output carefully and tracing the error back to the classifier. I fixed it by being more explicit in my instructions.

This is precisely the kind of judgment that separates an engineer who uses AI tools from one who is used by them.

---

## Routing Logic

Each category maps to a fixed destination queue:

| Category           | Queue         |
|--------------------|---------------|
| Bug Report         | Engineering   |
| Incident/Outage    | Engineering   |
| Feature Request    | Product       |
| Billing Issue      | Billing       |
| Technical Question | IT/Security   |
| Confidence < 70%   | Triage        |

The Triage fallback is intentional : if the model isn't confident enough about its classification, a human should make the call rather than risk misrouting. Routing logic lives entirely in `router.py` with no AI involvement, which makes it deterministic and easy to test.

---

## Escalation Logic

A record is flagged for human review if any of the following are true:

- Confidence score is below 70%
- The message contains keywords: "outage", "down for all users", "multiple users affected", "urgent", "critical", "production down"
- The category is Billing Issue and the discrepancy between dollar amounts in the message exceeds $500

I chose these criteria because they map to the three main risk vectors in a B2B support context: model uncertainty, operational severity, and financial impact. The keyword check runs on the raw message rather than the LLM output; this is deliberate, so escalation can't be bypassed by a misclassification.

---

## Prompt Design

I used a single API call per message that returns classification, enrichment, and summary together. This reduces latency, cost, and failure points compared to chaining multiple calls.

The system prompt includes:
- A clear role definition
- Explicit constraints on allowed category and priority values
- Extraction rules with null/empty fallbacks for missing fields
- Two few-shot examples covering the hardest edge case (Bug Report vs Incident/Outage boundary)
- A strict instruction to return raw JSON only — no markdown, no explanation

Temperature is set to 0 for consistency. The same input always produces the same output, which matters for a triage system where reproducibility is expected.

One known issue: Llama 3.3 occasionally produces trailing commas in JSON arrays, which is invalid JSON. The classifier includes a cleaning function that strips these before parsing.

---

## What I Would Do Differently at Production Scale

**Reliability:** Add retry logic with exponential backoff for API failures. Currently the pipeline logs the error and moves on; at scale, you'd want to retry transient failures before skipping.

**Cost and latency:** Batch multiple messages into a single API call where possible. For high volume pipelines, a smaller model could handle straightforward classifications with a larger model reserved for low confidence cases.

**Trigger mechanism:** Replace `sample_inputs.py` with a real webhook trigger -> an HTTP endpoint that accepts inbound messages and queues them for processing. This would make the pipeline event-driven rather than batch-run.

**Output destination:** Write records to a database or a tool like Airtable instead of a flat JSON file. This enables querying, filtering, and building dashboards on top of the data.

**Confidence calibration:** Track whether confidence scores actually match real world accuracy over time. If the model says 95% confident but misclassifies frequently, the escalation threshold needs adjusting.

---

## Phase 2 : What I Would Add Next

- **Feedback loop:** Let agents mark a classification as incorrect. Feed those corrections back into few shot examples to improve accuracy over time.
- **Duplicate detection:** Flag messages that look like follow-ups to an existing open ticket.
- **Multi-language support:** The current prompt handles English only. Adding language detection and translation would extend coverage for international customers.

---

## How to Run

```bash
pip install groq python-dotenv
# Add your GROQ_API_KEY to a .env file
python pipeline.py
# Results saved to output/results.json
```
