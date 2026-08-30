from __future__ import annotations

import logging
from typing import Any

import numpy as np

from .features import FeatureEngineer

logger = logging.getLogger(__name__)

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import (
        average_precision_score,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
    )
    from sklearn.model_selection import train_test_split
    SKLEARN_AVAILABLE = True
except Exception:  # pragma: no cover - the fallback is used only in minimal environments
    SKLEARN_AVAILABLE = False


def rule_probability(tx: dict[str, Any]) -> float:
    signals = [
        min(1.0, max(0.0, (float(tx.get("amount_deviation", 1)) - 1) / 5)),
        min(1.0, float(tx.get("velocity_1h", 1)) / 12),
        float(tx.get("merchant_novelty", 0)),
        float(tx.get("identity_risk", 0)),
        float(tx.get("device_novelty", 0)),
        float(tx.get("session_anomaly", 0)),
        float(tx.get("graph_risk", 0)),
        1 - float(tx.get("intent_match", 1)),
        1 - float(tx.get("agent_authorized", 1)),
    ]
    return float(min(0.995, max(.01, .04 + .13 * sum(signals))))


class DefenseModel:
    def __init__(self, seed: int = 42):
        self.seed = seed
        self.features = FeatureEngineer()
        self.model: Any = None
        self.base_transactions: list[dict[str, Any]] = []
        self.adaptive_examples: list[dict[str, Any]] = []
        self.version = "mcvega-v0"

    def fit(self, transactions: list[dict[str, Any]], adaptive: bool = False) -> None:
        self.base_transactions = transactions if not self.base_transactions else self.base_transactions
        if adaptive:
            training = self.base_transactions + self.adaptive_examples
        else:
            training = transactions
        if not SKLEARN_AVAILABLE:
            self.model = None
            return
        x = np.asarray(self.features.matrix(training), dtype=float)
        y = np.asarray([1 if tx.get("is_fraud") else 0 for tx in training], dtype=int)
        self.model = RandomForestClassifier(
            n_estimators=90,
            max_depth=9,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            random_state=self.seed,
            n_jobs=1,
        )
        self.model.fit(x, y)
        self.version = f"mcvega-v{len(self.adaptive_examples) // 3 + 1}"
        logger.info("trained %s on %d transactions (%d adaptive examples)", self.version, len(training), len(self.adaptive_examples))

    def add_adaptive_examples(self, transactions: list[dict[str, Any]]) -> None:
        self.adaptive_examples.extend([dict(tx, is_fraud=True) for tx in transactions])
        self.fit(self.base_transactions, adaptive=True)

    def predict_probability(self, tx: dict[str, Any], model: str = "mcvega") -> float:
        if model == "rule":
            return rule_probability(tx)
        if self.model is None:
            probability = rule_probability(tx)
        else:
            probability = float(self.model.predict_proba(np.asarray([self.features.vectorize(tx)]))[0][1])
        # Hard policy guardrails complement learned detection for authorization semantics.
        if float(tx.get("intent_match", 1)) < .25 or float(tx.get("agent_authorized", 1)) < .5 or float(tx.get("agent_authenticated", 1)) < .5:
            probability = max(probability, .88)
        return min(.999, max(.001, probability))

    def explain(self, tx: dict[str, Any], probability: float) -> list[str]:
        candidates = {
            "Intent/action mismatch": 1 - float(tx.get("intent_match", 1)),
            "Agent exceeded authorization scope": 1 - float(tx.get("agent_authorized", 1)),
            "Agent authentication failure": 1 - float(tx.get("agent_authenticated", 1)),
            "Transaction velocity above profile": min(1, float(tx.get("velocity_1h", 1)) / 8),
            "Amount deviates from historical average": min(1, max(0, (float(tx.get("amount_deviation", 1)) - 1) / 4)),
            "Merchant is new to this customer": float(tx.get("merchant_novelty", 0)),
            "Device fingerprint is novel": float(tx.get("device_novelty", 0)),
            "Connected entity cluster has elevated risk": float(tx.get("graph_risk", 0)),
            "Identity consistency is weak": float(tx.get("identity_risk", 0)),
            "Session behavior is anomalous": float(tx.get("session_anomaly", 0)),
            "Cross-border context differs from baseline": float(tx.get("cross_border", 0)),
        }
        return [name for name, value in sorted(candidates.items(), key=lambda item: item[1], reverse=True) if value > .25][:5] or (["No material anomaly detected"] if probability < .35 else ["Composite risk across weak signals"])

    def feature_importance(self) -> list[dict[str, Any]]:
        if self.model is None or not hasattr(self.model, "feature_importances_"):
            return []
        values = sorted(zip(self.features.names, self.model.feature_importances_), key=lambda item: item[1], reverse=True)
        return [{"feature": name, "importance": round(float(value), 4)} for name, value in values[:10]]

    def predict(self, tx: dict[str, Any], model: str = "mcvega") -> dict[str, Any]:
        probability = self.predict_probability(tx, model)
        policy_block = float(tx.get("intent_match", 1)) < .25 or float(tx.get("agent_authorized", 1)) < .5 or float(tx.get("agent_authenticated", 1)) < .5
        if policy_block or probability >= .80:
            decision = "BLOCK"
        elif probability >= .58:
            decision = "REVIEW"
        elif probability >= .35:
            decision = "STEP_UP"
        else:
            decision = "ALLOW"
        signals = self.explain(tx, probability)
        attack_type = tx.get("attack_type") if probability >= .35 else None
        return {
            "transaction_id": tx.get("transaction_id", "unidentified"),
            "risk_score": round(probability, 4),
            "fraud_probability": round(probability, 4),
            "attack_type": attack_type or "LEGITIMATE_OR_UNKNOWN",
            "decision": decision,
            "confidence": round(abs(probability - .5) * 2, 4),
            "explanation": signals[0] if signals else "Composite risk score",
            "top_signals": signals,
            "model": model,
            "model_version": self.version,
        }

    def evaluate(self, transactions: list[dict[str, Any]], model: str = "mcvega") -> dict[str, Any]:
        if not transactions:
            return self._empty_metrics()
        y = np.asarray([1 if tx.get("is_fraud") else 0 for tx in transactions], dtype=int)
        scores = np.asarray([self.predict_probability(tx, model) for tx in transactions])
        predicted = (scores >= .5).astype(int)
        return self.metrics_from_arrays(y, predicted, scores)

    @staticmethod
    def metrics_from_arrays(y: np.ndarray, predicted: np.ndarray, scores: np.ndarray) -> dict[str, Any]:
        if not SKLEARN_AVAILABLE:
            tp = int(((y == 1) & (predicted == 1)).sum()); fp = int(((y == 0) & (predicted == 1)).sum()); fn = int(((y == 1) & (predicted == 0)).sum()); tn = int(((y == 0) & (predicted == 0)).sum())
            precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn)
            f1 = 2 * precision * recall / max(.0001, precision + recall)
            return {"precision": precision, "recall": recall, "f1": f1, "roc_auc": None, "pr_auc": None, "false_positive_rate": fp / max(1, fp + tn), "false_negative_rate": fn / max(1, fn + tp), "confusion_matrix": [[tn, fp], [fn, tp]]}
        tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
        return {
            "precision": round(float(precision_score(y, predicted, zero_division=0)), 4),
            "recall": round(float(recall_score(y, predicted, zero_division=0)), 4),
            "f1": round(float(f1_score(y, predicted, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y, scores)), 4) if len(set(y)) > 1 else None,
            "pr_auc": round(float(average_precision_score(y, scores)), 4) if len(set(y)) > 1 else None,
            "false_positive_rate": round(float(fp / max(1, fp + tn)), 4),
            "false_negative_rate": round(float(fn / max(1, fn + tp)), 4),
            "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
        }

    @staticmethod
    def _empty_metrics() -> dict[str, Any]:
        return {"precision": 0, "recall": 0, "f1": 0, "roc_auc": None, "pr_auc": None, "false_positive_rate": 0, "false_negative_rate": 0, "confusion_matrix": [[0, 0], [0, 0]]}
