# Design: Pipeline Failure Summarizer (v1)

## Architecture Overview

Four stages, run in sequence, each independently testable:

```
[1. Retrieve]  -->  [2. Assemble Context]  -->  [3. Generate]  -->  [4. Validate & Display]
   Snowflake            Python dict/JSON          Claude API         Python (schema check)
```

No orchestration framework, no agent loop — v1 is intentionally linear so each LLM
concept (tool use, grounding, structured output) is visible as a separate, readable
function rather than hidden inside a framework.

---

## Stage 1: Retrieve (`get_latest_failure()`)

**Responsibility:** Talk to Snowflake, return a failure record or `None`.

**Definition of "most recent failure":** The single most recent row where
`STATE = 'FAILED'`, scoped to a specific named task, looked back over a fixed
2-hour window, ordered by `COMPLETED_TIME DESC`, limit 1.

**Inputs:**
- `task_name: str` — fully qualified, e.g. `PROD_TASK.SCHEMA_TASK.<task_name>`
  (database `PROD_TASK`, schema `SCHEMA_TASK`)
- `lookback_hours: int` — default `2`

**Implementation:**
- Use `snowflake-connector-python` with a read-only role.
- Query `INFORMATION_SCHEMA.TASK_HISTORY()` with explicit time bounds — do not rely
  on the function's own default window:
  ```sql
  SELECT *
  FROM TABLE(PROD_TASK.INFORMATION_SCHEMA.TASK_HISTORY(
    SCHEDULED_TIME_RANGE_START => DATEADD('hour', -2, CURRENT_TIMESTAMP()),
    TASK_NAME => 'SCHEMA_TASK.<task_name>'
  ))
  WHERE STATE = 'FAILED'
  ORDER BY COMPLETED_TIME DESC
  LIMIT 1;
  ```
  (`COMPLETED_TIME`, not `SCHEDULED_TIME`, drives "most recent" — a task can sit
  queued before it actually runs and fails.)
- Also pull the prior *successful* run of the same task within the same window
  (limit 1, `STATE = 'SUCCEEDED'`) for comparison context.
- If nothing failed in the last 2 hours, this is a `None` result — not an error.
  A quiet pipeline is the expected common case, and the caller should say so
  plainly ("no failure in the last 2 hours") rather than treating it as an error
  or silently generating a false summary.

**Output (Python dict):**
```python
{
  "task_name": str,
  "error_code": str,
  "error_message": str,
  "failed_sql": str,
  "scheduled_time": datetime,
  "warehouse": str,
  "last_success_time": datetime | None,
}
```

**Failure mode:** If no failed run exists, return `None` — caller must short-circuit
here and never proceed to Stage 3 with empty data.

---

## Stage 2: Assemble Context (`build_context(record: dict) -> dict`)

**Responsibility:** Shape the raw Snowflake record into exactly what the prompt needs
— no more, no less. This is the "only give the analyst what's relevant" step.

- Strip anything not needed (e.g. internal query IDs).
- Truncate `failed_sql` to a reasonable length (e.g. 2000 chars) to control token
  usage and avoid burying the error in noise.
- No PII/business data should ever reach this stage — Stage 1's query only touches
  metadata tables, not underlying business tables, so this is enforced structurally,
  not just by convention.

---

## Stage 3: Generate (`summarize_failure(context: dict) -> dict`)

**Responsibility:** Call Claude, get back a structured explanation.

**Model:** claude-sonnet-4-6 (via Anthropic API)

**System prompt (fixed, not user-editable in v1):**
> "You are analyzing a Snowflake pipeline failure. You will be given error details,
> the failed SQL, and (if available) the last successful run for comparison. Base
> your answer only on the information provided — do not assume table or column
> names that are not explicitly mentioned. Respond with JSON only, matching this
> exact schema: `{root_cause: string, evidence: string, suggested_fix: string,
> confidence: "high"|"medium"|"low"}`. If the error message is ambiguous or
> truncated, set confidence to \"low\" rather than guessing."

**User message:** the JSON-serialized context from Stage 2.

**Why JSON-only output:** this is the "structured output" concept — instead of a
free-text paragraph, we force a fixed shape so Stage 4 can mechanically verify it
rather than eyeballing it.

---

## Stage 4: Validate & Display (`validate_and_show(raw_response: str)`)

**Responsibility:** Don't trust the model blindly — check its work before showing it.

- Parse `raw_response` as JSON. If parsing fails → retry generation once with a
  stricter reminder ("respond with JSON only, no markdown fences").
- If parsing fails a second time → show the raw response with a visible
  `[UNVALIDATED]` flag rather than pretending it's a clean answer.
- Confirm all four required fields are present and `confidence` is one of the three
  allowed values.
- Return a plain dict/status to the caller (`{"status": "ok"|"unvalidated"|"empty",
  ...fields}`) — `validate.py` has no knowledge of Streamlit; it just decides
  whether the data is trustworthy. Display logic lives entirely in `app.py`.

---

## Error Handling Summary

| Failure point | Behavior |
|---|---|
| No failed task found | Return "no failure found" — stop before Stage 3 |
| Snowflake connection error | Fail loudly with the connection error — do not fall back to a fake/mock response |
| Claude API error/timeout | Retry once, then surface the error clearly |
| Malformed JSON from Claude | Retry once with stricter instructions, then show `[UNVALIDATED]` raw output |
| Missing/invalid confidence field | Treat as validation failure — same path as malformed JSON |

## File/Module Layout (for the tasks.md breakdown)

```
pipeline_summarizer/
  retrieve.py      # Stage 1
  context.py       # Stage 2
  generate.py      # Stage 3 (Claude API call, system prompt lives here)
  validate.py      # Stage 4 (returns status dict, no UI knowledge)
  app.py           # Streamlit UI: button, calls the four stages, renders result
  config.py        # Snowflake + Anthropic credentials (from env vars, never hardcoded)
```

## Open Design Questions (to resolve before/during tasks.md)
1. ~~Should `main.py` accept a specific task name, or always default to "most recent
   failure"?~~ **Resolved:** v1 targets one fixed, named task —
   `PROD_TASK.SCHEMA_TASK.<task_name>` — with a 2-hour lookback. No multi-task
   scanning in v1; that's a natural v2 extension once the single-task loop works.
2. Retry logic — same Claude call repeated, or should the retry prompt include the
   invalid output so the model can self-correct? (v1 assumption: include the invalid
   output in the retry, since it's more instructive to see this pattern.)
