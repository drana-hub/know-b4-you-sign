"""Talks to Claude and returns a validated, snippet-checked analysis.

NEW TO PYTHON? Things to know for this file:
  - `async def` defines an ASYNC function. Inside it, `await something` means
    "start this slow task (like a network call), and let other work happen while
    we wait for the answer". Talking to Claude over the internet is slow, so we
    use async to avoid blocking everything else.
  - `try: ... except SomeError: ...` runs the code in `try`; if it fails with that
    kind of error, the `except` block runs instead of the program crashing.
  - `**some_dict` "unpacks" a dictionary into keyword arguments. If
    d = {"a": 1, "b": 2}, then Thing(**d) is the same as Thing(a=1, b=2).
"""

import json
import logging

from anthropic import AsyncAnthropic, APIError

from .config import settings
from .prompt import SYSTEM_PROMPT, build_user_prompt
from .schemas import (
    ANALYSIS_JSON_SCHEMA,
    AnalysisResult,
    EnrichedAnalysisResult,
    Reference,
    RetrievedKnowledge,
    VerifiedFlaggedClause,
    verify_snippet,
)

# A logger lets us print diagnostic messages (to the server console / logs)
# instead of using bare print(). The name "analyzer" tags where the message came from.
logger = logging.getLogger("analyzer")

# Create ONE client for the whole program. It knows our API key (from settings).
_client = AsyncAnthropic(api_key=settings.anthropic_api_key)


# Defining our own error type. `class AnalyzeError(Exception)` means "AnalyzeError
# is a kind of Exception". We `raise` it when the analysis can't be produced, and
# the web route (main.py) catches it and turns it into a friendly HTTP error.
class AnalyzeError(Exception):
    """Raised when we cannot produce a validated result. The message is safe to show."""


async def analyze_document(
    document_text: str,
    document_type: str,
    retrieved: list[RetrievedKnowledge],
) -> EnrichedAnalysisResult:
    # Build the message we'll send to Claude, injecting the retrieved knowledge
    # (defined in prompt.py). If `retrieved` is empty, the prompt simply has no
    # reference section and this behaves like Phase 1.
    user_prompt = build_user_prompt(document_text, document_type, retrieved)

    # A quick lookup of retrieved entries by their key, so we can turn the model's
    # cited keys back into full reference objects below.
    retrieved_by_key = {}
    for entry in retrieved:
        retrieved_by_key[entry.key] = entry

    # We'll remember the last error here in case both attempts fail.
    # `Exception | None` means "this holds an Exception, or nothing (None)".
    last_error: Exception | None = None

    # Try at most twice. `range(2)` produces 0 then 1, so the loop body runs once
    # as attempt 0, and again as attempt 1 only if the first attempt didn't return.
    for attempt in range(2):
        # --- 1. Ask Claude --------------------------------------------------
        try:
            response = await _client.messages.create(
                model=settings.model_name,
                max_tokens=settings.max_tokens,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_prompt}],
                # This constrains Claude to reply in our exact JSON shape.
                output_config={
                    "format": {"type": "json_schema", "schema": ANALYSIS_JSON_SCHEMA}
                },
            )
        except APIError as exc:
            # A network/HTTP problem (bad key, rate limit, server error). Stop and
            # report a friendly message. `raise ... from exc` keeps the original
            # error attached for debugging.
            raise AnalyzeError(
                "We couldn't reach the analysis service. Please try again in a moment."
            ) from exc

        # The model can refuse for safety reasons. Treat that as a clean stop.
        if response.stop_reason == "refusal":
            raise AnalyzeError("The analysis service declined to process this content.")

        # --- 2. Pull the text out of Claude's reply -------------------------
        # The reply is a list of "blocks". We want the text block. Loop over the
        # blocks and grab the first one whose type is "text".
        raw_text = ""
        for block in response.content:
            if block.type == "text":
                raw_text = block.text
                break  # stop at the first text block

        # --- 3. Parse + validate -------------------------------------------
        try:
            # `json.loads` turns the JSON text into a Python dictionary.
            data = json.loads(raw_text)
            # `.model_validate` checks that dictionary against our AnalysisResult
            # shape. If anything is wrong/missing, it raises an error.
            parsed = AnalysisResult.model_validate(data)
        except Exception as exc:
            # Bad JSON or a shape that didn't match. Remember it and let the loop
            # try a second time (a fresh generation often succeeds).
            last_error = exc
            continue  # jump back to the top of the for-loop

        # --- 4. Verify each quote, building an enriched result --------------
        # For every flagged clause, check whether its quote really appears in the
        # user's document, and attach that True/False as `snippet_verified`.
        verified_clauses = []
        for clause in parsed.flagged_clauses:
            was_found = verify_snippet(document_text, clause.original_snippet)

            # The model returned a list of reference KEYS. Turn each into a full
            # Reference object — but ONLY if we actually provided that key. This
            # drops any reference the model invented (a grounding safety check,
            # just like verifying the snippet).
            resolved_references = []
            for key in clause.references:
                if key in retrieved_by_key:
                    entry = retrieved_by_key[key]
                    resolved_references.append(
                        Reference(key=entry.key, title=entry.title, source=entry.source)
                    )

            # `clause.model_dump(exclude={"references"})` turns the clause into a
            # dict WITHOUT its raw key-list; `**` spreads those fields in, and we
            # supply snippet_verified plus the resolved Reference objects.
            verified_clause = VerifiedFlaggedClause(
                **clause.model_dump(exclude={"references"}),
                snippet_verified=was_found,
                references=resolved_references,
            )
            verified_clauses.append(verified_clause)

        # Assemble and return the final object. Returning here ENDS the function,
        # so the loop does not run a second time on success.
        return EnrichedAnalysisResult(
            document_type=parsed.document_type,
            summary=parsed.summary,
            flagged_clauses=verified_clauses,
            overall_risk_note=parsed.overall_risk_note,
            confidence_note=parsed.confidence_note,
            disclaimer=parsed.disclaimer,
        )

    # If we reach here, both attempts failed to parse/validate.
    logger.warning("analysis failed after retry: %s", last_error)
    raise AnalyzeError("The analysis came back in an unexpected format. Please try again.")
