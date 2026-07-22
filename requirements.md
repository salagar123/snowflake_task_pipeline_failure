# Requirements: Pipeline Failure Summarizer (v1)

## Overview
An LLM-powered tool that reads a failed Snowflake Task or Query, retrieves relevant
context (error message, failed SQL, recent run history), and produces a plain-English
root-cause summary with a suggested fix. Intended as a learning project covering:
tool/function calling, grounding LLM output in retrieved data, and structured output.

## User Stories

1. As a BI/Data Engineer, when a Snowflake Task fails, I want a plain-English
   explanation of *why* it failed, so I don't have to manually parse error codes.
2. As a BI/Data Engineer, I want the summary to reference the actual failed SQL and
   error text (not a generic guess), so I trust the explanation.
3. As a BI/Data Engineer, I want a suggested next step (e.g. "check if column X was
   renamed upstream"), so I can act on it instead of just understanding it.
4. As a learner, I want each step of the pipeline (retrieve → prompt → generate →
   validate) to be separately inspectable, so I can see how each LLM concept works
   in isolation.

## Functional Requirements

### FR1 — Failure Retrieval (the "tool")
- Given a task name (or "most recent failure"), query Snowflake's
  `INFORMATION_SCHEMA.TASK_HISTORY()` (or `QUERY_HISTORY()` for ad-hoc queries) to
  retrieve: task/query ID, error code, error message, failed SQL text, start/end time,
  warehouse used.
- If no failure is found, return a clear "no failure found" result — do not proceed
  to the LLM step.

### FR2 — Context Assembly
- Combine the retrieved failure record into a single structured context object
  (JSON) that will be passed into the prompt.
- Optionally include the last 1–2 successful runs of the same task for comparison
  ("this worked yesterday, here's what changed").

### FR3 — Summary Generation
- Send the context object to Claude with a system prompt that constrains it to:
  - Only reference facts present in the provided context (no speculation about
    tables/columns not mentioned in the error).
  - Return a structured response: `root_cause`, `evidence` (which part of the
    error/SQL supports the root cause), `suggested_fix`, `confidence` (high/medium/low).
- Output must be valid JSON matching a fixed schema (validate before displaying).

### FR4 — Guardrails
- Read-only: this tool never modifies, retries, or resumes the failed task. It only
  reads history and explains it.
- If the model's response fails schema validation, retry once; if it fails again,
  surface the raw error to the user instead of a broken summary.
- Confidence must be "low" if the error message is truncated or ambiguous — no
  forcing a confident-sounding answer from thin evidence.

### FR5 — Output
- Streamlit web app: a single page with a "Check for failures" button, showing
  task name, failure time, root cause, evidence, suggested fix, and confidence
  (color-coded: green/yellow/red) once run.
- If validation fails ([UNVALIDATED] path from Stage 4), the raw output is shown
  in the UI with a visible warning banner, not hidden or silently cleaned up.
- If no failure is found in the lookback window, the app shows a plain "no
  failure found" state rather than an empty screen.

## Non-Functional Requirements
- No production credentials — trial account only.
- Warehouse used for queries must have `AUTO_SUSPEND` ≤ 60s to control cost.
- No PII or business data should be included in the LLM context — only
  metadata/error text.

## Out of Scope (v1)
- Auto-remediation (retrying or fixing the task automatically).
- Slack/email alerting integration.
- Multi-task / DAG-level failure correlation.
- dbt-specific log parsing (may be added in v2).

## Acceptance Criteria
- [ ] Given a deliberately broken Snowflake Task, the tool retrieves the correct
      failure record.
- [ ] The generated summary references the actual error text (spot-checkable against
      raw `TASK_HISTORY` output).
- [ ] Invalid/malformed LLM output is caught by schema validation, not shown to the user.
- [ ] Running the tool against a task with no failures returns a clear "no failure"
      message rather than an error or hallucinated summary.
