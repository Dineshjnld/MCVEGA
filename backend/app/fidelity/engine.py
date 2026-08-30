from __future__ import annotations

from typing import Any

import numpy as np


def _hist_similarity(left: np.ndarray, right: np.ndarray, bins: int = 8) -> float:
    if len(left) == 0 or len(right) == 0:
        return 0.0
    low = float(min(left.min(), right.min())); high = float(max(left.max(), right.max()))
    if high <= low:
        return 1.0
    edges = np.linspace(low, high, bins + 1)
    a, _ = np.histogram(left, edges, density=True); b, _ = np.histogram(right, edges, density=True)
    a = a / max(1e-9, a.sum()); b = b / max(1e-9, b.sum())
    return float(max(0.0, 1 - np.abs(a - b).sum() / 2))


def _mean_similarity(left: list[float], right: list[float], scale: float) -> float:
    if not left or not right:
        return 0.0
    return float(max(0.0, 1 - abs(float(np.mean(left)) - float(np.mean(right))) / max(scale, float(np.mean(right)) * 2, 1)))


def score_fidelity(scenario: dict[str, Any], reference: list[dict[str, Any]]) -> dict[str, Any]:
    generated = scenario.get("transactions", [])
    if not generated or not reference:
        return {"transaction_fidelity": 0, "behavior_fidelity": 0, "graph_fidelity": 0, "temporal_fidelity": 0, "sequence_fidelity": 0, "constraint_compliance": 0, "feature_realism": 0, "overall_fidelity": 0, "metric_label": "Synthetic realism/fidelity proxy; no real Mastercard data used."}
    amount_g = np.asarray([float(x.get("amount", 0)) for x in generated]); amount_r = np.asarray([float(x.get("amount", 0)) for x in reference])
    velocity_g = [float(x.get("velocity_1h", 0)) for x in generated]; velocity_r = [float(x.get("velocity_1h", 0)) for x in reference]
    time_g = [float(x.get("hour_deviation", 0)) for x in generated]; time_r = [float(x.get("hour_deviation", 0)) for x in reference]
    graph_g = [float(x.get("graph_risk", 0)) for x in generated]; graph_r = [float(x.get("graph_risk", 0)) for x in reference]
    transaction = _hist_similarity(amount_g, amount_r)
    behavior = (_hist_similarity(np.asarray(velocity_g), np.asarray(velocity_r)) + _mean_similarity(time_g, time_r, 3)) / 2
    graph = _hist_similarity(np.asarray(graph_g), np.asarray(graph_r))
    temporal = _mean_similarity(time_g, time_r, 3)
    sequence = min(1.0, len(scenario.get("behavior_sequence", [])) / 4) * (1 if len(generated) >= 3 else .6)
    constraints = sum(1 for tx in generated if 1 <= float(tx.get("amount", 0)) <= 100000 and tx.get("currency") == "INR" and tx.get("transaction_id")) / len(generated)
    realism = sum(1 for tx in generated if tx.get("customer_id") and tx.get("merchant_id") and tx.get("device_id") and tx.get("timestamp")) / len(generated)
    components = {
        "transaction_fidelity": round(transaction, 4),
        "behavior_fidelity": round(float(behavior), 4),
        "graph_fidelity": round(graph, 4),
        "temporal_fidelity": round(temporal, 4),
        "sequence_fidelity": round(float(sequence), 4),
        "constraint_compliance": round(float(constraints), 4),
        "feature_realism": round(float(realism), 4),
    }
    components["overall_fidelity"] = round(float(np.mean(list(components.values()))), 4)
    components["metric_label"] = "Synthetic realism/fidelity proxy; no real Mastercard data used."
    return components
