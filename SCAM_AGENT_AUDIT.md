# Scam Agent engineering audit

## Execution and data flow

`main.py` loads an explicit investigation JSON into `FraudState`. The Planner
creates a phase plan, the Coordinator runs independent analysis agents from
isolated state snapshots, merges their owned result keys, then runs Risk,
Alert, and Workflow Executor in dependency order. Scam output is stored in
`state["scam_result"]`; Risk consumes it as one specialist result, Alert
consumes Risk, and Evidence Agent packages the final state.

## Root causes found

1. The application selected `demo_data/fraud_case_2.json` when no case was
   supplied. That made demonstration content the production default.
2. Scam Agent read only four `payment` keys and used a generic `state.message`
   fallback. Audio transcription overwrote that generic field, losing source
   provenance and potentially replacing a real SMS.
3. Scam output contained free-text reasons and explanation without evidence
   identifiers or quotes. Pydantic validation checked shape only, so invented
   conclusions could pass.
4. No-evidence handling still called an LLM and depended on its response;
   unsupported fraud labels were silently changed to `Unknown` after analysis.
5. Scam Agent constructed a Gemini client in its constructor. Because the
   global registry constructs agents at import time, missing cloud credentials
   could prevent the whole workflow from starting before any case was read.
6. `agents/scam_agent/test.py` called `ScamAgent.execute` with the wrong state
   type and embedded seven fabricated communications. `tests/workflow_test.py`
   was a presentation demo with fabricated customer data and a fake success
   report, not a validation test.
7. The Coordinator correctly isolates parallel analysis writes, but only
   merges each agent's declared result key. Therefore an analysis agent must
   never depend on another parallel agent's output; Scam Agent now depends
   only on raw investigation state.

## Remediation

- Removed automatic demo-case resolution and bundled demo cases.
- Rebuilt Scam Agent with typed `EvidenceItem` and `EvidenceFinding` contracts.
  It collects only supplied payment, communications, attachment text, and an
  explicitly transcribed supplied audio file. It never uses `state.message`.
- The model receives evidence IDs and must return an exact quote for every
  finding. The agent rejects unknown IDs and non-verbatim quotes.
- No usable evidence returns deterministic structured JSON with
  `status: INSUFFICIENT_EVIDENCE` and `"Insufficient evidence."`.
- Gemini, Groq graph/risk, and Gemini alert clients are now initialized only
  when their agent actually executes, avoiding import-time credential failure.
- Replaced fabricated Scam test script and workflow demonstration test with
  focused, deterministic state-contract tests that use injected responses and
  realistic investigation fields.

## Remaining system-level risks outside the Scam Agent

- Transaction, Device, Graph, Risk, and Alert still rely on external LLMs and
  do not uniformly enforce evidence citations or a common retry/timeout/input
  budget policy.
- Workflow Executor logs freeze/lock operations as complete but does not call
  a bank integration for them; it must not be treated as a real intervention
  until those services are wired and idempotency/audit controls exist.
- Mail Analysis retrieves mailbox data independently of the case. Its scope
  and consent boundary should be made explicit before using it in production.
