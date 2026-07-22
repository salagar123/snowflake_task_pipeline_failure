import json
import anthropic
import config

SYSTEM_PROMPT = """You are analyzing a Snowflake pipeline failure. You will be given \
error details, the failed SQL, and (if available) the last successful run for \
comparison. Base your answer only on the information provided - do not assume \
table or column names that are not explicitly mentioned. Respond with JSON only, \
no markdown fences, no preamble, matching this exact schema:

{"root_cause": string, "evidence": string, "suggested_fix": string, \
"confidence": "high"|"medium"|"low"}

If the error message is ambiguous or truncated, set confidence to "low" rather \
than guessing."""


def summarize_failure(context: dict, retry_with: str = None) -> str:
    """
    Calls Claude with the failure context. Returns the raw text response
    (validation happens in validate.py, this stage doesn't parse anything).
    If retry_with is provided, it's the invalid prior response - included so
    the model can self-correct instead of repeating the same mistake blind.
    """
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    user_message = json.dumps(context, indent=2)
    if retry_with:
        user_message += (
            f"\n\nYour previous response was not valid JSON matching the schema:\n"
            f"{retry_with}\n\nRespond again with ONLY valid JSON matching the schema."
        )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    return "".join(block.text for block in response.content if block.type == "text")
