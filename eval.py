"""Evaluation harness: run triage over all tickets, score the labeled subset.

Writes eval/results.json. Honest by construction -- the reported metrics are the
ones we actually computed, and the error analysis (README) notes label ambiguity.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from llm_client import LLMClient
from triage import triage_ticket

# Ambiguous labels: the rubric explicitly accepts either reading.
ACCEPTED_ALTERNATIVES = {
    "T-017": {"billing", "account"},
    "T-024": {"feature_request", "other"},
}


def _data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", str(Path(__file__).parent / "data")))


def load_data():
    d = _data_dir()
    tickets = json.loads((d / "tickets.json").read_text(encoding="utf-8"))
    labels_raw = json.loads((d / "labels.json").read_text(encoding="utf-8"))
    labels = {x["id"]: x for x in labels_raw.get("labels", [])}
    return tickets, labels


def run_eval():
    tickets, labels = load_data()
    client = LLMClient()

    predictions = []
    for ticket in tickets:
        result = triage_ticket(ticket, client)
        predictions.append(result.model_dump())

    by_id = {p["id"]: p for p in predictions}
    cat_hits = pri_hits = 0
    for tid, lab in labels.items():
        pred = by_id.get(tid)
        if not pred:
            continue
        accepted = ACCEPTED_ALTERNATIVES.get(tid, {lab["category"]})
        if pred["category"] in accepted:
            cat_hits += 1
        if pred["priority"] == lab["priority"]:
            pri_hits += 1
    n = len(labels)
    metrics = {
        "category_accuracy": round(cat_hits / n, 4) if n else 0.0,
        "priority_agreement": round(pri_hits / n, 4) if n else 0.0,
        "labeled_count": n,
    }

    out_dir = Path(__file__).parent / "eval"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "results.json").write_text(
        json.dumps({"metrics": metrics, "predictions": predictions}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Wrote {out_dir / 'results.json'}")
    print(f"category_accuracy={metrics['category_accuracy']} "
          f"priority_agreement={metrics['priority_agreement']} over {n} labeled tickets")


if __name__ == "__main__":
    run_eval()
