from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np


MERCHANT_CATEGORIES = ["grocery", "electronics", "travel", "utilities", "fashion", "gaming", "health"]
COUNTRIES = ["IN", "SG", "AE", "GB"]


class PaymentDigitalTwin:
    def __init__(self, seed: int = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.random = random.Random(seed)
        self.entities: dict[str, list[dict[str, Any]]] = {}
        self.transactions: list[dict[str, Any]] = []
        self._build_entities()

    def _build_entities(self) -> None:
        self.entities["customers"] = [
            {"customer_id": f"cust_{i:04d}", "segment": self.random.choice(["everyday", "premium", "new-to-credit"]), "home_country": "IN"}
            for i in range(250)
        ]
        self.entities["accounts"] = [{"account_id": f"acct_{i:04d}", "customer_id": f"cust_{i:04d}", "age_days": self.random.randint(30, 1800)} for i in range(250)]
        self.entities["cards"] = [{"card_id": f"card_{i:04d}", "account_id": f"acct_{i:04d}", "type": self.random.choice(["credit", "debit", "virtual"])} for i in range(250)]
        self.entities["devices"] = [{"device_id": f"device_{i:04d}", "customer_id": f"cust_{i:04d}", "trust": round(self.random.uniform(.55, .99), 3)} for i in range(250)]
        self.entities["merchants"] = [{"merchant_id": f"merchant_{i:03d}", "category": self.random.choice(MERCHANT_CATEGORIES), "country": "IN", "risk": round(self.random.uniform(.05, .45), 3)} for i in range(80)]
        self.entities["agents"] = [{"agent_id": f"ShoppingAgent-{i:03d}", "customer_id": f"cust_{i:04d}", "authenticated": True, "authorized": True, "scope": "grocery under 500"} for i in range(40)]
        self.entities["intents"] = [{"intent_id": f"intent_{i:04d}", "agent_id": f"ShoppingAgent-{i % 40:03d}", "category": "grocery", "max_amount": 500} for i in range(100)]

    def generate_transactions(self, size: int = 1000) -> list[dict[str, Any]]:
        size = max(1, min(100_000, int(size)))
        rows: list[dict[str, Any]] = []
        start = datetime.now(timezone.utc) - timedelta(days=30)
        for i in range(size):
            customer_index = i % len(self.entities["customers"])
            customer = self.entities["customers"][customer_index]
            account = self.entities["accounts"][customer_index]
            card = self.entities["cards"][customer_index]
            device = self.entities["devices"][customer_index]
            merchant = self.entities["merchants"][int(self.rng.integers(0, len(self.entities["merchants"])))]
            is_fraud = bool(i % 11 == 0 or (i % 37 == 0))
            attack_type = "VELOCITY_ABUSE_001" if i % 11 == 0 else ("SYNTH_IDENTITY_001" if i % 37 == 0 else None)
            base = float(self.rng.lognormal(mean=np.log(95), sigma=.55))
            amount = base * (4.5 if is_fraud and i % 11 == 0 else (2.6 if is_fraud else 1.0))
            timestamp = start + timedelta(minutes=int(i * (30 * 24 * 60 / size)))
            hour = timestamp.hour
            row = {
                "transaction_id": f"txn_{i:07d}",
                "customer_id": customer["customer_id"],
                "account_id": account["account_id"],
                "card_id": card["card_id"],
                "merchant_id": merchant["merchant_id"],
                "merchant_category": merchant["category"],
                "device_id": device["device_id"],
                "agent_id": None,
                "intent_id": None,
                "ip": f"203.0.113.{customer_index % 250 + 1}",
                "country": "IN",
                "channel": self.random.choice(["card-not-present", "wallet", "ecommerce"]),
                "amount": round(max(1, amount), 2),
                "currency": "INR",
                "timestamp": timestamp.isoformat(),
                "is_fraud": is_fraud,
                "attack_type": attack_type,
                "amount_deviation": round((amount / 95), 4),
                "velocity_1h": round(float(self.rng.uniform(1, 3 if not is_fraud else 12)), 3),
                "hour_deviation": round(abs(hour - 14) / 6, 3),
                "merchant_novelty": round(float(self.rng.uniform(.05, .35 if not is_fraud else .8)), 3),
                "account_age_days": account["age_days"] if not is_fraud or attack_type != "SYNTH_IDENTITY_001" else self.random.randint(5, 30),
                "identity_risk": round(float(self.rng.uniform(.02, .25 if not is_fraud else .88)), 3),
                "device_novelty": round(float(self.rng.uniform(.02, .3 if not is_fraud else .9)), 3),
                "connected_accounts": self.random.randint(0, 3 if not is_fraud else 9),
                "device_reuse": round(float(self.rng.uniform(.05, .25 if not is_fraud else .9)), 3),
                "agent_authenticated": 1.0,
                "agent_authorized": 1.0,
                "permission_scope_ratio": 1.0,
                "intent_match": 1.0,
                "merchant_risk": merchant["risk"] + (.3 if is_fraud else 0),
                "cross_border": 0.0,
                "session_anomaly": round(float(self.rng.uniform(.02, .25 if not is_fraud else .82)), 3),
                "graph_risk": round(float(self.rng.uniform(.03, .25 if not is_fraud else .78)), 3),
                "scenario_phase": 0.0,
            }
            rows.append(row)
        self.transactions = rows
        return rows

    def summary(self) -> dict[str, Any]:
        return {
            "customers": len(self.entities["customers"]),
            "accounts": len(self.entities["accounts"]),
            "cards": len(self.entities["cards"]),
            "merchants": len(self.entities["merchants"]),
            "devices": len(self.entities["devices"]),
            "agents": len(self.entities["agents"]),
            "transactions": len(self.transactions),
            "data_label": "Synthetic payment data generated for research and demonstration.",
        }

    def graph(self, entity_id: str | None = None) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        def add_node(node_id: str, label: str, kind: str, risk: float = .1) -> None:
            if not any(n["id"] == node_id for n in nodes):
                nodes.append({"id": node_id, "label": label, "kind": kind, "risk": round(float(risk), 3)})
        for customer in self.entities["customers"][:8]:
            add_node(customer["customer_id"], customer["customer_id"], "customer", .12)
            account_id = customer["customer_id"].replace("cust", "acct")
            card_id = customer["customer_id"].replace("cust", "card")
            device_id = customer["customer_id"].replace("cust", "device")
            ip_id = f"ip_{customer['customer_id'].split('_')[-1]}"
            transaction_id = f"txn_graph_{customer['customer_id'].split('_')[-1]}"
            add_node(account_id, account_id, "account", .14)
            add_node(card_id, card_id, "card", .16)
            add_node(device_id, device_id, "device", .18)
            add_node(ip_id, ip_id, "ip", .16)
            add_node(transaction_id, transaction_id, "transaction", .12)
            edges.extend([{ "source": customer["customer_id"], "target": account_id, "relation": "owns" }, { "source": account_id, "target": card_id, "relation": "owns" }, { "source": customer["customer_id"], "target": device_id, "relation": "uses" }, { "source": device_id, "target": ip_id, "relation": "shares_ip" }, { "source": card_id, "target": transaction_id, "relation": "pays" }])
        for merchant in self.entities["merchants"][:12]:
            add_node(merchant["merchant_id"], merchant["merchant_id"], "merchant", merchant["risk"])
        add_node("ShoppingAgent-042", "ShoppingAgent-042", "agent", .61)
        add_node("intent_grocery_042", "intent_grocery_042", "intent", .28)
        add_node("device_new_909", "device_new_909", "device", .86)
        add_node("merchant_electronics_909", "merchant_electronics_909", "merchant", .74)
        add_node("cust_target_042", "cust_target_042", "customer", .64)
        add_node("acct_target_042", "acct_target_042", "account", .72)
        add_node("card_synth_042", "card_synth_042", "card", .68)
        add_node("ip_198_51_100_42", "ip_198_51_100_42", "ip", .71)
        add_node("txn_agent_drift_042", "txn_agent_drift_042", "transaction", .92)
        edges.extend([
            {"source": "cust_target_042", "target": "ShoppingAgent-042", "relation": "authorizes"},
            {"source": "ShoppingAgent-042", "target": "intent_grocery_042", "relation": "operates_under"},
            {"source": "ShoppingAgent-042", "target": "device_new_909", "relation": "uses"},
            {"source": "device_new_909", "target": "merchant_electronics_909", "relation": "pays"},
            {"source": "device_new_909", "target": "acct_target_042", "relation": "shares_device"},
            {"source": "cust_target_042", "target": "acct_target_042", "relation": "owns"},
            {"source": "acct_target_042", "target": "card_synth_042", "relation": "owns"},
            {"source": "card_synth_042", "target": "txn_agent_drift_042", "relation": "pays"},
            {"source": "txn_agent_drift_042", "target": "ip_198_51_100_42", "relation": "interacts"},
        ])
        if entity_id and any(n["id"] == entity_id for n in nodes):
            connected = {entity_id}
            changed = True
            while changed:
                changed = False
                for edge in edges:
                    if edge["source"] in connected or edge["target"] in connected:
                        for key in ("source", "target"):
                            if edge[key] not in connected:
                                connected.add(edge[key]); changed = True
            nodes = [n for n in nodes if n["id"] in connected]
            edges = [e for e in edges if e["source"] in connected and e["target"] in connected]
        return {"nodes": nodes, "edges": edges, "focus": entity_id, "suspicious_cluster": ["ShoppingAgent-042", "device_new_909", "merchant_electronics_909", "acct_target_042"]}
