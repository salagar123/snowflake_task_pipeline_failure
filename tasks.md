# Tasks: Pipeline Failure Summarizer (v1)

Each task is small, independently runnable, and testable before moving to the next.
Work top to bottom — don't start Stage 3 tasks until Stage 1/2 are verified working
against real Snowflake data.

---

## Setup

- [ ] **T0.1** — Create `pipeline_summarizer/` project folder with the file layout
      from `design.md` (`retrieve.py`, `context.py`, `generate.py`, `validate.py`,
      `main.py`, `config.py`).
- [ ] **T0.2** — Create `config.py` with `task_name`, `lookback_hours = 2`, and
      Snowflake/Anthropic credentials pulled from environment variables (never
      hardcoded). Add a `.env.example` file documenting required variables.
- [ ] **T0.3** — Install dependencies: `snowflake-connector-python`, `anthropic`,
      `python-dotenv`. Confirm you can connect to Snowflake with a simple
      `SELECT CURRENT_VERSION();` test script before writing any real logic.

**Checkpoint:** you can run a throwaway script that connects to Snowflake and
prints something back. Don't proceed until this works.

---

## Stage 1 — Retrieve

- [ ] **T1.1** — In Snowflake, deliberately break your target task (e.g. reference a
      nonexistent column) so you have a real failure to test against.
- [ ] **T1.2** — Write `retrieve.py::get_latest_failure()` implementing the query
      from `design.md` (2-hour window, `TASK_NAME` filter, `COMPLETED_TIME DESC`).
- [ ] **T1.3** — Test it standalone: run it against your broken task, confirm it
      returns a dict with `error_message` and `failed_sql` populated correctly.
- [ ] **T1.4** — Test the "no failure" path: run it against a task that hasn't
      failed in the last 2 hours, confirm it returns `None` (not an exception, not
      a fake record).

**Checkpoint:** `retrieve.py` reliably returns real failure data or `None` —
nothing else touches Claude yet.

---

## Stage 2 — Assemble Context

- [ ] **T2.1** — Write `context.py::build_context(record)` that strips unneeded
      fields and truncates `failed_sql` to 2000 chars.
- [ ] **T2.2** — Print the output of `build_context()` and manually check: does this
      contain everything a human would need to diagnose the failure, and nothing
      irrelevant? This is a judgment check, not a unit test — read it like you're
      the one debugging it.

**Checkpoint:** you have a clean, small JSON object ready to hand to the model.

---

## Stage 3 — Generate

- [ ] **T3.1** — Write `generate.py::summarize_failure(context)` with the fixed
      system prompt from `design.md` and a call to the Anthropic API.
- [ ] **T3.2** — Run it against your real failure context. Read the raw response
      before doing any parsing — does it make sense? Is it grounded in the actual
      error, or does it feel like a generic guess?
- [ ] **T3.3** — Deliberately test the grounding constraint: hand it a context with
      a vague/truncated error message and confirm it says `confidence: low` rather
      than confidently inventing a cause.

**Checkpoint:** you're getting a JSON-shaped response back that's clearly grounded
in the specific failure you fed it, not a generic template answer.

---

## Stage 4 — Validate & Display

- [ ] **T4.1** — Write `validate.py::validate_and_show(raw_response)`: parse JSON,
      check required fields, check `confidence` is one of the three allowed values.
- [ ] **T4.2** — Test the retry path: temporarily mangle the system prompt (e.g.
      ask for XML instead of JSON) to force a validation failure, and confirm the
      retry logic kicks in correctly.
- [ ] **T4.3** — Test the final fallback: force two consecutive failures and
      confirm it shows `[UNVALIDATED]` output rather than crashing or showing a
      falsely-clean answer.

**Checkpoint:** bad output never silently reaches the screen dressed up as a
trustworthy answer.

---

## Wiring It Together

- [ ] **T5.1** — Write `main.py` that calls all four stages in sequence and prints
      the final formatted result from `design.md`.
- [ ] **T5.2** — End-to-end test: break the task again, run `main.py` from scratch,
      confirm the full pipeline works with no manual steps in between.
- [ ] **T5.3** — End-to-end "quiet" test: run `main.py` when nothing has failed,
      confirm you get a clear "no failure in the last 2 hours" message.

---

## Stretch (only after everything above works)

- [ ] **T6.1** — Add a second monitored task and generalize `config.py` to a list.
- [ ] **T6.2** — Add the prior-successful-run comparison data into the context
      (mentioned in `design.md` Stage 1, not required for v1 pass).
- [ ] **T6.3** — Swap CLI print statements for a simple Slack webhook post.
