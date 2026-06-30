"""LLM-as-judge — using a STRONGER model to grade our explanations.

Some things can't be measured by counting (precision/recall do that). "Is this
explanation accurate, clear, and not overstated?" is a judgment call. So we ask a
more capable model (Claude Sonnet — stronger than the Haiku that wrote the
analysis) to score each explanation against a fixed RUBRIC.

WHY this is OK, and its limits:
  - A judge model approximates a human reviewer's opinion, cheaply and at scale.
  - But judges have biases and aren't perfectly consistent, so we (a) pin it to a
    written rubric, (b) ask for a 1-5 score with a one-line reason, and (c) treat
    the result as a useful signal, not gospel. (This is exactly why we keep the
    deterministic precision/recall as our primary, reproducible metrics, and use
    the judge only for the genuinely fuzzy "quality" dimension.)
"""

import json

from anthropic import AsyncAnthropic

from app.config import settings
from app.schemas import VerifiedFlaggedClause

# A separate client + a stronger model than the analyzer uses.
_judge_client = AsyncAnthropic(api_key=settings.anthropic_api_key)

JUDGE_SYSTEM = """You are a strict senior reviewer grading the quality of plain-English explanations produced by a contract-comprehension tool (the tool is NOT a lawyer and does not give legal advice). For each flagged clause you are given, score the EXPLANATION from 1 to 5 using this rubric:

5 - Accurate, clearly written for a non-lawyer, severity is well-calibrated, and it does not overstate or bluff.
4 - Good and accurate, with a minor weakness in clarity or calibration.
3 - Mostly correct but vague, slightly miscalibrated, or partly generic.
2 - Misleading, materially incomplete, or overstated/bluffing.
1 - Wrong, or not actually about the clause it claims to describe.

Judge ONLY the explanation quality (plainEnglish + whyFlagged) against the quoted snippet. Be strict and consistent. Return a score and a one-line reason for every clause id you are given."""

# The exact JSON shape we want back (same structured-output technique as the app).
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "clauseId": {"type": "string"},
                    "score": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                    "reason": {"type": "string"},
                },
                "required": ["clauseId", "score", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["scores"],
    "additionalProperties": False,
}


def _build_judge_prompt(document_text: str, flags: list[VerifiedFlaggedClause]) -> str:
    # List each flag with the fields the judge needs to assess it.
    lines = []
    for flag in flags:
        lines.append(
            f"- clauseId: {flag.id}\n"
            f"  severity: {flag.severity}\n"
            f"  quoted snippet: \"{flag.original_snippet}\"\n"
            f"  plainEnglish: {flag.plain_english}\n"
            f"  whyFlagged: {flag.why_flagged}"
        )
    flags_block = "\n".join(lines)

    return f"""Here is the document that was analyzed:
--- DOCUMENT ---
{document_text}
--- END DOCUMENT ---

Score the explanation of each of these flagged clauses:
{flags_block}"""


async def judge_document(
    document_text: str, flags: list[VerifiedFlaggedClause]
) -> list[dict]:
    """Score every flag's explanation for one document.

    Returns a list of {"clause_id", "score", "reason"} dicts. If there are no
    flags, returns an empty list without calling the model.
    """
    if len(flags) == 0:
        return []

    response = await _judge_client.messages.create(
        model=settings.judge_model,
        max_tokens=2000,
        system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": _build_judge_prompt(document_text, flags)}],
        output_config={"format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
    )

    # Pull the JSON text out of the reply and parse it.
    raw_text = ""
    for block in response.content:
        if block.type == "text":
            raw_text = block.text
            break
    data = json.loads(raw_text)

    # Reshape into simple snake_case dicts for the runner to use.
    results = []
    for item in data["scores"]:
        results.append(
            {
                "clause_id": item["clauseId"],
                "score": item["score"],
                "reason": item["reason"],
            }
        )
    return results
