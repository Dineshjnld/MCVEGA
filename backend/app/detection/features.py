from __future__ import annotations

import math
from typing import Any


class FeatureEngineer:
    names = [
        "amount_log", "amount_deviation", "merchant_category_risk", "velocity_1h", "hour_deviation",
        "merchant_novelty", "account_age_norm", "identity_risk", "device_novelty", "connected_accounts",
        "device_reuse", "agent_authenticated", "agent_authorized", "permission_scope_ratio", "intent_match",
        "merchant_risk", "cross_border", "session_anomaly", "graph_risk", "channel_risk",
    ]
    category_risk = {"grocery": .08, "utilities": .05, "health": .12, "fashion": .22, "travel": .32, "gaming": .38, "electronics": .48}
    channel_risk = {"wallet": .08, "ecommerce": .12, "card-not-present": .20, "agentic": .26, "bank-transfer": .34}

    def vectorize(self, tx: dict[str, Any]) -> list[float]:
        amount = float(tx.get("amount", 0) or 0)
        age = float(tx.get("account_age_days", 365) or 365)
        return [
            math.log1p(max(0.0, amount)),
            float(tx.get("amount_deviation", max(1.0, amount / 100))),
            self.category_risk.get(str(tx.get("merchant_category", "unknown")), .25),
            float(tx.get("velocity_1h", 1)),
            float(tx.get("hour_deviation", 0)),
            float(tx.get("merchant_novelty", 0)),
            min(1.0, age / 1000),
            float(tx.get("identity_risk", 0)),
            float(tx.get("device_novelty", 0)),
            min(1.0, float(tx.get("connected_accounts", 0)) / 10),
            float(tx.get("device_reuse", 0)),
            float(tx.get("agent_authenticated", 1)),
            float(tx.get("agent_authorized", 1)),
            float(tx.get("permission_scope_ratio", 1)),
            float(tx.get("intent_match", 1)),
            min(1.0, float(tx.get("merchant_risk", 0))),
            float(tx.get("cross_border", 0)),
            float(tx.get("session_anomaly", 0)),
            float(tx.get("graph_risk", 0)),
            self.channel_risk.get(str(tx.get("channel", "ecommerce")), .18),
        ]

    def matrix(self, transactions: list[dict[str, Any]]) -> list[list[float]]:
        return [self.vectorize(tx) for tx in transactions]
