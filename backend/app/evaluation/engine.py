from __future__ import annotations

from typing import Any

import numpy as np

from ..detection.model import DefenseModel, rule_probability
try:
    from sklearn.model_selection import train_test_split
except Exception:  # pragma: no cover
    train_test_split = None


def evaluate_detectors(transactions: list[dict[str, Any]], detector: DefenseModel) -> dict[str, Any]:
    if not transactions:
        return {"dataset_size": 0, "baseline_rule": detector._empty_metrics(), "standard_ml": detector._empty_metrics(), "mcvega_adaptive": detector._empty_metrics(), "model": {"name": "Random Forest with deterministic policy guardrails", "feature_count": len(detector.features.names), "version": detector.version, "feature_importance": []}, "data_label": "Synthetic payment data generated for research and demonstration."}
    if train_test_split and len(transactions) >= 20:
        train, test = train_test_split(transactions, test_size=.25, random_state=detector.seed, stratify=[int(bool(tx.get("is_fraud"))) for tx in transactions])
    else:
        split = max(1, int(len(transactions) * .75)); train, test = transactions[:split], transactions[split:]
    standard = DefenseModel(detector.seed)
    standard.base_transactions = list(train)
    standard.fit(list(train))
    adaptive = DefenseModel(detector.seed)
    adaptive.base_transactions = list(train)
    adaptive.adaptive_examples = list(detector.adaptive_examples)
    adaptive.fit(list(train), adaptive=bool(adaptive.adaptive_examples))
    y = np.asarray([1 if tx.get("is_fraud") else 0 for tx in test], dtype=int)
    rule_scores = np.asarray([rule_probability(tx) for tx in test])
    rule_pred = (rule_scores >= .5).astype(int)
    ml_scores = np.asarray([standard.predict_probability(tx, "standard_ml") for tx in test])
    ml_pred = (ml_scores >= .5).astype(int)
    adaptive_scores = np.asarray([adaptive.predict_probability(tx, "mcvega") for tx in test])
    adaptive_pred = (adaptive_scores >= .5).astype(int)
    return {
        "dataset_size": len(transactions),
        "test_size": len(test),
        "baseline_rule": detector.metrics_from_arrays(y, rule_pred, rule_scores),
        "standard_ml": detector.metrics_from_arrays(y, ml_pred, ml_scores),
        "mcvega_adaptive": detector.metrics_from_arrays(y, adaptive_pred, adaptive_scores),
        "model": {"name": "Random Forest with deterministic policy guardrails", "feature_count": len(detector.features.names), "version": adaptive.version, "feature_importance": adaptive.feature_importance()},
        "data_label": "Synthetic payment data generated for research and demonstration.",
    }


def attack_metrics(scenarios: list[dict[str, Any]], decisions: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    generated = sum(len(s.get("transactions", [])) for s in scenarios)
    detected = sum(sum(1 for d in ds if d.get("decision") in {"BLOCK", "REVIEW", "STEP_UP"}) for ds in decisions.values())
    families = len({s.get("attack_id") for s in scenarios})
    mutation_count = sum(1 for s in scenarios if s.get("mutation"))
    return {
        "attack_diversity": families,
        "scenario_count": len(scenarios),
        "transaction_count": generated,
        "mutation_count": mutation_count,
        "attack_detection_rate": round(detected / max(1, generated), 4),
        "attack_success_rate": round(1 - detected / max(1, generated), 4),
    }
