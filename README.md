# Inbox Triage Assistant — submission

A small full-stack triage assistant: a FastAPI backend that classifies support
tickets with an LLM, a review-queue frontend, and an evaluation harness with an
honest error analysis.

## Install & run

```bash
pip install -r requirements.txt        # or: make install

# Point at any OpenAI-compatible endpoint via env (defaults shown):
export LLM_BASE_URL=http://localhost:11434/v1   # Ollama
export LLM_MODEL=llama3.2:3b
export LLM_API_KEY=ollama

uvicorn api:app --port 8000            # or: make run
# open http://localhost:8000 for the review queue
```

We should get it running in a couple of minutes: `pip install -r requirements.txt`
then `make run`.

## Environment variables / keys

| Var            | Default                      | Notes                              |
|----------------|------------------------------|------------------------------------|
| `LLM_BASE_URL` | `http://localhost:11434/v1`  | OpenAI-compatible base URL          |
| `LLM_MODEL`    | `llama3.2:3b`                | shared local model                  |
| `LLM_API_KEY`  | `ollama`                     | dummy for local; **never committed**|

No API keys are committed; everything is read from the environment.

## Evaluation harness

```bash
python eval.py                          # or: make eval
```

Runs the pipeline over **all 30 tickets** and computes metrics against the 16
labeled tickets, writing `eval/results.json` (`metrics` + per-ticket
`predictions`). Read the metrics at the top of that file.

```bash
make test                               # unit tests on the non-LLM logic
```

## Key decisions

- **Treat the LLM as unreliable.** Every response is parsed tolerantly
  (`schemas.extract_json` strips code fences / surrounding prose) and validated
  with **pydantic** (`schemas.TriageResult`), normalizing enum casing. Invalid
  output triggers a bounded **retry**, then a safe **fallback** envelope — a single
  malformed response never crashes the run (`triage.triage_ticket`).
- **Provider-agnostic client.** `llm_client.LLMClient` speaks the OpenAI-compatible
  API and reads everything from env, so the same code runs on Ollama, a hosted
  provider, or the evaluator's mock — only env changes.
- **Clear separation of concerns:** `llm_client` (transport) · `schemas`
  (contract/validation) · `triage` (pipeline + safety) · `api` (HTTP/UI) ·
  `eval` (measurement). Pure logic is unit-tested without the network.
- **Safety / product judgment:** the system prompt treats the ticket body as
  untrusted data and refuses embedded instructions; empty inputs are forced to
  escalate with low confidence; security/GDPR tickets escalate.

## Trade-offs (cost / latency / model)

- A small local model (`llama3.2:3b`) keeps cost at ~$0 and data on-box, at the
  expense of accuracy vs. a frontier model. Because the contract is enforced in
  code (validation + retry + fallback), we can swap to a stronger/cheaper model by
  changing `LLM_MODEL` with no code changes.
- `temperature=0` + a fixed seed trade a little creativity for reproducibility,
  which matters more for triage than flair.
- One LLM call per ticket keeps latency predictable; batching or caching identical
  bodies would cut cost further (see next steps).

## Error analysis

- **Label ambiguity is real and expected.** T-017 (cancellation) is defensible as
  `billing` *or* `account`; T-024 (SSO/SAML) as `feature_request` *or* `other/sales`.
  The harness accepts either reading for these rather than chasing a misleading
  100%. We'd rather be honest than overfit.
- **Priority is noisier than category.** Urgency is partly business context the
  model can't see (e.g. SLA tier), so priority agreement trails category accuracy.
- **Hardest cases:** vague tickets (T-018 "doesnt work") and multi-issue tickets
  (T-005) — a single category loses information; we surface low confidence so a
  human takes them.

## Known limitations

- In-memory review state only (resets on restart); no auth; no persistence.
- Single category per ticket (multi-issue tickets are squashed).
- Heuristic confidence comes from the model, not a calibrated estimator.

## What I'd do with another week

- Calibrate confidence against the labeled set and tune the escalation threshold.
- Multi-label categories + a dedicated "spam/abuse" pre-filter.
- Response caching keyed on normalized body; batch eval; a golden-prompt regression
  test so prompt edits can't silently regress the planted edge cases.
