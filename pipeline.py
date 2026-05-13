"""Entry point — runs all 5 messages through the ArcVault triage pipeline."""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

from classifier import classify
from router import get_routing_queue, get_escalation
from sample_inputs import MESSAGES

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_PATH = Path("output/results.json")


def build_record(message: dict, llm_result: dict) -> dict:
    """Combine the raw message, LLM output, and routing decisions into a final record."""
    category = llm_result["category"]
    confidence = llm_result["confidence_score"]

    routing_queue = get_routing_queue(category, confidence)
    escalation_flag, escalation_reason = get_escalation(category, confidence, message["raw_message"])

    return {
        "id": message["id"],
        "source": message["source"],
        "raw_message": message["raw_message"],
        "category": category,
        "priority": llm_result["priority"],
        "confidence_score": confidence,
        "core_issue": llm_result["core_issue"],
        "extracted_entities": llm_result["extracted_entities"],
        "urgency_signal": llm_result["urgency_signal"],
        "routing_queue": routing_queue,
        "escalation_flag": escalation_flag,
        "escalation_reason": escalation_reason,
        "summary": llm_result["summary"],
        "processed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def run_pipeline() -> None:
    """Process all messages and write results to output/results.json."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set. Add it to your .env file.")

    client = Groq(api_key=api_key)
    OUTPUT_PATH.parent.mkdir(exist_ok=True)

    results = []
    total = len(MESSAGES)

    print(f"\nArcVault Triage Pipeline - processing {total} messages\n{'-' * 50}")

    for message in MESSAGES:
        msg_id = message["id"]
        source = message["source"]
        print(f"[{msg_id}/{total}] {source}: {message['raw_message'][:60]}...")

        try:
            llm_result = classify(client, message)
            record = build_record(message, llm_result)
            results.append(record)

            flag = " ESCALATED" if record["escalation_flag"] else ""
            print(
                f"       -> {record['category']} | {record['priority']} | "
                f"confidence {record['confidence_score']:.0%} | "
                f"queue: {record['routing_queue']}{flag}"
            )

        except Exception as e:
            logger.error("Message %d failed: %s", msg_id, e)
            print(f"       -> ERROR (skipped) - see log above")

    OUTPUT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n{'-' * 50}")
    print(f"Done. {len(results)}/{total} records saved to {OUTPUT_PATH}\n")


if __name__ == "__main__":
    run_pipeline()
