import json
import generate

REQUIRED_FIELDS = {"root_cause", "evidence", "suggested_fix", "confidence"}
VALID_CONFIDENCE = {"high", "medium", "low"}


def _try_parse(raw_response: str) -> dict | None:
    try:
        parsed = json.loads(raw_response)
    except json.JSONDecodeError:
        return None

    if not REQUIRED_FIELDS.issubset(parsed.keys()):
        return None
    if parsed.get("confidence") not in VALID_CONFIDENCE:
        return None
    return parsed


def validate_and_prepare(context: dict) -> dict:
    """
    Runs generation, validates the result, retries once with the invalid output
    included if needed. Returns a status dict - no UI knowledge lives here,
    that's app.py's job.
    """
    raw_response = generate.summarize_failure(context)
    parsed = _try_parse(raw_response)

    if parsed is not None:
        return {"status": "ok", **parsed}

    # Retry once, showing the model its own invalid output
    raw_retry = generate.summarize_failure(context, retry_with=raw_response)
    parsed_retry = _try_parse(raw_retry)

    if parsed_retry is not None:
        return {"status": "ok", **parsed_retry}

    return {"status": "unvalidated", "raw_response": raw_retry}
