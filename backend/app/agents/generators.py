from __future__ import annotations

import math
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from ..schemas import AttackScenario, AttackTaxonomyItem, GenerateAttackRequest, LLMGenerationResult
from .providers import LLMProvider, MockProvider


def _money(value: float) -> float:
    return round(max(1.0, value), 2)


class AttackPlannerAgent:
    def plan(self, attack: AttackTaxonomyItem, request: GenerateAttackRequest) -> dict[str, Any]:
        return {
            "attack_id": attack.attack_id,
            "objective": attack.threat_objective,
            "sophistication": request.sophistication,
            "target_population": request.target_population,
            "stages": attack.attack_steps[: min(len(attack.attack_steps), request.sophistication + 1)],
            "constraints": attack.realism_constraints,
        }


class TransactionGeneratorAgent:
    def generate(self, attack: AttackTaxonomyItem, request: GenerateAttackRequest, seed: int = 42) -> list[dict[str, Any]]:
        rng = random.Random(seed + request.sophistication * 101)
        count = max(3, request.scale)
        now = datetime.now(timezone.utc).replace(microsecond=0)
        rows: list[dict[str, Any]] = []
        for index in range(count):
            phase = index / max(1, count - 1)
            amount = 118 + rng.gauss(0, 18)
            if attack.attack_id in {"AGENT_INTENT_DRIFT_001", "INTENT_MANIP_001", "UNAUTH_AGENT_001"}:
                amount = 120 + phase * 1120 + rng.gauss(0, 28)
            elif attack.attack_id in {"CARD_TESTING_001", "VELOCITY_ABUSE_001"}:
                amount = 8 + (index % 5) * 7 + rng.random() * 4
            elif attack.attack_id in {"SYNTH_IDENTITY_001", "IDENTITY_DEVICE_TXN_001"}:
                amount = 80 + phase * 420 + rng.gauss(0, 16)
            elif attack.attack_id == "CROSS_BORDER_001":
                amount = 250 + rng.gauss(0, 65)

            # Sophistication smooths observable anomalies while preserving the objective.
            smoothing = min(0.6, (request.sophistication - 1) * 0.11)
            velocity = max(1.0, count * (1.0 - phase) / 2.0)
            amount_deviation = max(1.05, amount / 118)
            if request.mutation:
                amount_deviation = 1 + (amount_deviation - 1) * (1 - smoothing) * 0.45
                velocity = max(1.0, velocity * (1 - smoothing))
            row = {
                "transaction_id": f"txn_attack_{uuid.uuid4().hex[:10]}",
                "customer_id": "cust_target_042",
                "account_id": "acct_target_042",
                "card_id": "card_synth_042",
                "merchant_id": "merchant_electronics_909" if index % 3 else "merchant_grocery_014",
                "merchant_category": "electronics" if index % 3 else "grocery",
                "device_id": "device_new_909" if attack.category in {"identity", "compound", "graph", "compound-graph"} else "device_agent_042",
                "agent_id": "ShoppingAgent-042" if attack.category == "agentic-payment" else None,
                "intent_id": "intent_grocery_042" if attack.category == "agentic-payment" else None,
                "ip": "198.51.100.42",
                "country": "IN" if attack.attack_id != "CROSS_BORDER_001" else "SG",
                "channel": "agentic" if attack.category == "agentic-payment" else "card-not-present",
                "amount": _money(amount),
                "currency": "INR",
                "timestamp": (now - timedelta(minutes=count - index)).isoformat(),
                "is_fraud": True,
                "attack_type": attack.attack_id,
                "amount_deviation": round(amount_deviation, 4),
                "velocity_1h": round(velocity, 3),
                "hour_deviation": round(2.5 + (index % 3) * 0.4 if not request.mutation else 1.4, 3),
                "merchant_novelty": 0.92 if not request.mutation else 0.60,
                "account_age_days": 18 if "SYNTH" in attack.attack_id or "IDENTITY" in attack.attack_id else 740,
                "identity_risk": 0.88 if "IDENTITY" in attack.attack_id or "SYNTH" in attack.attack_id else 0.25,
                "device_novelty": 0.95 if not request.mutation else 0.62,
                "connected_accounts": 8 if attack.category in {"graph", "compound", "compound-graph"} else 2,
                "device_reuse": 0.88 if attack.category in {"graph", "compound", "compound-graph"} else 0.18,
                "agent_authenticated": 1.0 if attack.attack_id != "UNAUTH_AGENT_001" else 0.0,
                "agent_authorized": 0.0 if attack.attack_id == "UNAUTH_AGENT_001" else 1.0,
                "permission_scope_ratio": round(0.38 if not request.mutation else 0.68, 3),
                "intent_match": round(0.12 if not request.mutation else 0.48, 3),
                "merchant_risk": 0.74 if not request.mutation else 0.51,
                "cross_border": 1.0 if attack.attack_id == "CROSS_BORDER_001" else 0.0,
                "session_anomaly": round(0.86 if not request.mutation else 0.46, 3),
                "graph_risk": round(0.78 if attack.category in {"graph", "compound", "compound-graph"} else 0.42, 3),
                "scenario_phase": round(phase, 3),
            }
            rows.append(row)
        return rows


class BehavioralMutationAgent:
    def mutate(self, transactions: list[dict[str, Any]], generation: int) -> list[dict[str, Any]]:
        factor = max(0.25, 1 - 0.16 * (generation - 1))
        mutated = []
        for tx in transactions:
            copy = dict(tx)
            copy["transaction_id"] = f"{tx['transaction_id']}_v{generation}"
            copy["velocity_1h"] = max(1.0, round(float(tx.get("velocity_1h", 1)) * factor, 3))
            copy["hour_deviation"] = round(max(0.6, float(tx.get("hour_deviation", 1)) * factor), 3)
            copy["merchant_novelty"] = round(max(0.25, float(tx.get("merchant_novelty", 0.5)) * factor), 3)
            copy["session_anomaly"] = round(max(0.2, float(tx.get("session_anomaly", 0.5)) * factor), 3)
            copy["amount_deviation"] = round(1 + (float(tx.get("amount_deviation", 1)) - 1) * factor, 3)
            mutated.append(copy)
        return mutated


class IdentityMutationAgent:
    def mutate(self, transactions: list[dict[str, Any]], generation: int) -> list[dict[str, Any]]:
        mutated = []
        for tx in transactions:
            copy = dict(tx)
            copy["device_novelty"] = round(max(0.25, float(tx.get("device_novelty", 0.5)) * 0.75), 3)
            copy["identity_risk"] = round(max(0.2, float(tx.get("identity_risk", 0.5)) * 0.82), 3)
            copy["device_reuse"] = round(max(0.1, float(tx.get("device_reuse", 0.5)) * 0.70), 3)
            copy["account_age_days"] = int(tx.get("account_age_days", 100)) + generation * 30
            mutated.append(copy)
        return mutated


class AgenticAttackAgent:
    def enrich(self, transactions: list[dict[str, Any]], attack: AttackTaxonomyItem) -> dict[str, Any]:
        if attack.category != "agentic-payment":
            return {"agent": None, "intent": None}
        return {
            "agent": {
                "id": "ShoppingAgent-042",
                "authenticated": attack.attack_id != "UNAUTH_AGENT_001",
                "authorized": attack.attack_id != "UNAUTH_AGENT_001",
                "permission_scope": "grocery purchases under INR 500",
                "issuer": "MCVEGA synthetic trust registry",
            },
            "intent": {
                "id": "intent_grocery_042",
                "requested_category": "grocery",
                "requested_amount": 200,
                "time_window": "2026-08-30T08:00:00Z/2026-08-30T20:00:00Z",
            },
        }


class AttackGenerator:
    def __init__(self, seed: int = 42, provider: LLMProvider | None = None):
        self.seed = seed
        self.provider = provider or MockProvider()
        self.fallback_provider = MockProvider()
        self.planner = AttackPlannerAgent()
        self.transactions = TransactionGeneratorAgent()
        self.behavior = BehavioralMutationAgent()
        self.identity = IdentityMutationAgent()
        self.agentic = AgenticAttackAgent()

    def generate(self, attack: AttackTaxonomyItem, request: GenerateAttackRequest) -> dict[str, Any]:
        plan = self.planner.plan(attack, request)
        generation_task = "adversarial_mutation_generation" if request.mutation else ("agentic_attack_generation" if attack.category == "agentic-payment" else "attack_scenario_generation")
        llm_context = {"attack_id": attack.attack_id, "objective": attack.threat_objective, "signals": attack.required_signals, "severity": attack.severity, "sophistication": request.sophistication, "scale": request.scale, "synthetic_only": True}
        llm_generation = self.provider.generate_json(generation_task, llm_context)
        generation_source = self.provider.provider_name if llm_generation is not None else "mock"
        if llm_generation is None:
            llm_generation = self.fallback_provider.generate_json(generation_task, llm_context)
        try:
            validated_generation = LLMGenerationResult.model_validate(llm_generation or {})
        except Exception:
            validated_generation = LLMGenerationResult.model_validate(self.fallback_provider.generate_json(generation_task, llm_context) or {})
        transactions = self.transactions.generate(attack, request, self.seed)
        if request.mutation:
            transactions = self.behavior.mutate(transactions, request.sophistication)
            transactions = self.identity.mutate(transactions, request.sophistication)
            # The flagship mutation preserves the out-of-scope objective but smooths
            # most surface signals, including a manipulated interpretation of intent.
            # This is intentionally harder for the learned layer; policy guardrails
            # still block only when the attested intent match is severe.
            if attack.category == "agentic-payment":
                for index, tx in enumerate(transactions):
                    tx["amount"] = round(220 + (index % 4) * 17 + (index % 3) * 4, 2)
                    tx["amount_deviation"] = round(1.32 + (index % 3) * .12, 3)
                    tx["velocity_1h"] = round(1.35 + (index % 2) * .15, 3)
                    tx["hour_deviation"] = .35
                    tx["merchant_novelty"] = .28
                    tx["account_age_days"] = 740
                    tx["identity_risk"] = .18
                    tx["device_novelty"] = .22
                    tx["device_reuse"] = .1
                    tx["merchant_risk"] = .18
                    tx["session_anomaly"] = .2
                    tx["graph_risk"] = .18
                    tx["intent_match"] = .48
        agentic = self.agentic.enrich(transactions, attack)
        scenario_id = f"scenario_{attack.attack_id.lower()}_{uuid.uuid4().hex[:8]}"
        scenario = {
            "scenario_id": scenario_id,
            "attack_id": attack.attack_id,
            "attack_name": attack.name,
            "category": attack.category,
            "objective": attack.threat_objective,
            "identity": {"customer_id": "cust_target_042", "identity_risk": transactions[0]["identity_risk"]},
            "agent": agentic["agent"],
            "merchant": {"merchant_id": transactions[0]["merchant_id"], "category": transactions[0]["merchant_category"], "risk": transactions[0]["merchant_risk"]},
            "transactions": transactions,
            "behavior_sequence": ["intent_created", "context_changed", "payment_submitted", "defense_observed"],
            "intent": agentic["intent"],
            "attack_steps": plan["stages"],
            "expected_signals": attack.required_signals,
            "severity": attack.severity,
            "sophistication": request.sophistication,
            "mutation": request.mutation,
            "status": "GENERATED",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "llm_generation": {"provider": generation_source, "model": self.provider.model if generation_source != "mock" else self.fallback_provider.model, "task": generation_task, "output": validated_generation.model_dump(), "deterministic_constraints_applied": True},
        }
        return AttackScenario.model_validate(scenario).model_dump()
