from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from ..agents.generators import AttackGenerator
from ..agents.providers import build_evaluator_provider, build_generation_provider
from ..core.config import settings
from ..detection.model import DefenseModel
from ..evaluation.engine import attack_metrics, evaluate_detectors
from ..fidelity.engine import score_fidelity
from ..schemas import GenerateAttackRequest, LLMGenerationResult
from ..simulation.digital_twin import PaymentDigitalTwin
from ..store import Store
from ..taxonomy import TAXONOMY_BY_ID, taxonomy_as_dicts
from ..workflows.adversarial_campaign import LangGraphCampaignOrchestrator


class MCVEGAService:
    def __init__(self) -> None:
        self.twin = PaymentDigitalTwin(settings.random_seed)
        self.base_transactions = self.twin.generate_transactions(1000)
        self.detector = DefenseModel(settings.random_seed)
        self.detector.base_transactions = self.base_transactions
        self.detector.fit(self.base_transactions)
        self.generation_provider = build_generation_provider()
        self.evaluator_provider = build_evaluator_provider()
        self.generator = AttackGenerator(settings.random_seed, self.generation_provider)
        self.store = Store(settings.database_url)
        self.store.seed_entities(self.twin.entities, self.base_transactions)
        self.last_evaluation: dict[str, Any] | None = None
        self.campaigns: list[dict[str, Any]] = []
        self.scenarios: list[dict[str, Any]] = []
        self.activity: list[dict[str, Any]] = []
        self._threats_cache: dict[str, Any] | None = None
        self.active_workflow: dict[str, Any] = {
            "workflow_id": None,
            "attack_id": None,
            "status": "IDLE",
            "stage": None,
            "started_at": None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def record_activity(self, event_type: str, summary: str, severity: str = "INFO", metadata: dict[str, Any] | None = None) -> None:
        """Append an auditable event emitted by a real service operation."""
        event_metadata = metadata or {}
        self.activity.insert(0, {
            "event_id": f"evt_{uuid.uuid4().hex[:10]}",
            "event_type": event_type,
            "summary": summary,
            "severity": severity,
            "metadata": event_metadata,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        del self.activity[50:]
        if event_type == "LANGGRAPH_NODE" and event_metadata.get("workflow_id"):
            self.active_workflow.update({
                "workflow_id": event_metadata["workflow_id"],
                "attack_id": self.active_workflow.get("attack_id"),
                "status": "RUNNING",
                "stage": event_metadata.get("node"),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
        elif event_type == "CAMPAIGN_COMPLETED":
            self.active_workflow.update({
                "status": "COMPLETED",
                "stage": "finalize_campaign",
                "workflow_id": event_metadata.get("workflow_id") or self.active_workflow.get("workflow_id"),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
        elif event_type == "WORKFLOW_FALLBACK":
            self.active_workflow.update({
                "status": "FALLBACK",
                "stage": "fallback",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })

    def activity_feed(self, limit: int = 8) -> dict[str, Any]:
        return {"events": self.activity[:max(1, min(limit, 50))], "generated_at": datetime.now(timezone.utc).isoformat()}

    def live_analysis(self) -> dict[str, Any]:
        """Build the current analyst telemetry snapshot from observed backend state."""
        stage_order = [
            ("discover_threat", "Threat discovery"),
            ("generate_initial", "Attack generation"),
            ("detect_initial", "Blue Team detection"),
            ("mutate_attack", "Attack mutation"),
            ("measure_weakness", "Weakness analysis"),
            ("adapt_defense", "Defense adaptation"),
            ("evaluate_resilience", "Resilience evaluation"),
            ("finalize_campaign", "Campaign evidence"),
        ]
        stage_index = {name: index for index, (name, _) in enumerate(stage_order)}
        workflow = self.active_workflow
        scenario = self.scenarios[-1] if self.scenarios else None
        decisions = self.detect_many(scenario.get("transactions", [])) if scenario else []
        decision_counts = {
            "BLOCK": sum(1 for decision in decisions if decision.get("decision") == "BLOCK"),
            "REVIEW": sum(1 for decision in decisions if decision.get("decision") in {"REVIEW", "STEP_UP"}),
            "ALLOW": sum(1 for decision in decisions if decision.get("decision") == "ALLOW"),
        }
        signal_counts: dict[str, int] = {}
        for decision in decisions:
            for signal in decision.get("top_signals", []):
                signal_counts[signal] = signal_counts.get(signal, 0) + 1
        signals = [
            {"name": name, "observations": count}
            for name, count in sorted(signal_counts.items(), key=lambda item: item[1], reverse=True)[:5]
        ]
        detection_rate = (
            sum(decision.get("decision") != "ALLOW" for decision in decisions) / len(decisions)
            if decisions else None
        )
        latest_event = next((event for event in self.activity if event["event_type"] == "LANGGRAPH_NODE"), None)
        current_node = workflow.get("stage") or (latest_event or {}).get("metadata", {}).get("node")
        return {
            "status": workflow.get("status", "IDLE"),
            "workflow_id": workflow.get("workflow_id"),
            "attack_id": workflow.get("attack_id") or (scenario or {}).get("attack_id"),
            "active_node": current_node,
            "stage_label": dict(stage_order).get(current_node, "Waiting for an operation"),
            "stage_index": stage_index.get(current_node, -1),
            "stage_count": len(stage_order),
            "scenario_id": (scenario or {}).get("scenario_id"),
            "attack_name": (scenario or {}).get("attack_name"),
            "severity": (scenario or {}).get("severity"),
            "fidelity": (scenario or {}).get("fidelity", {}).get("overall_fidelity"),
            "detection_rate": round(detection_rate, 4) if detection_rate is not None else None,
            "decision_counts": decision_counts,
            "signals": signals,
            "last_event": latest_event,
            "updated_at": workflow.get("updated_at") or datetime.now(timezone.utc).isoformat(),
            "data_label": "Live telemetry derived from the running synthetic workflow and detector state.",
        }

    def analyst_briefing(self) -> dict[str, Any]:
        """Return an evidence-derived markdown briefing without invoking an LLM.

        This stays deliberately deterministic: the presentation layer can use an
        AI-native renderer while every statement is traceable to current campaign,
        evaluation, or activity records.
        """
        campaign = self.campaigns[-1] if self.campaigns else None
        evaluation = self.last_evaluation
        latest_events = self.activity[:2]

        def percent(value: Any) -> str:
            return f"{float(value) * 100:.1f}%" if value is not None else "not yet measured"

        attacks = sum(len(s.get("transactions", [])) for s in self.scenarios)
        detected = self._lab_totals()[1]
        campaign_title = campaign.get("title", "No campaign has run") if campaign else "No campaign has run"
        evolution = campaign.get("evolution", []) if campaign else []
        initial_rate = evolution[0].get("detection_rate") if len(evolution) > 0 else None
        mutated_rate = evolution[1].get("detection_rate") if len(evolution) > 1 else None
        adapted_rate = evolution[-1].get("detection_rate") if len(evolution) > 2 else None
        gain = (adapted_rate - mutated_rate) if adapted_rate is not None and mutated_rate is not None else None
        f1 = evaluation.get("mcvega_adaptive", {}).get("f1") if evaluation else None
        false_positive_rate = evaluation.get("mcvega_adaptive", {}).get("false_positive_rate") if evaluation else None
        initial = campaign.get("initial_scenario", {}) if campaign else {}
        mutated = campaign.get("mutated_scenario", {}) if campaign else {}
        orchestration = campaign.get("orchestration", {}) if campaign else {}

        executive = "\n".join([
            "## Current operating picture",
            f"**{campaign_title}** is the latest controlled adversarial simulation. The lab has generated **{attacks} synthetic payment events** and the current controls have flagged **{detected}** for intervention.",
            "",
            "### Measured posture",
            f"- Adaptive detector F1: **{percent(f1)}**",
            f"- False-positive rate: **{percent(false_positive_rate)}**",
            f"- Initial detection: **{percent(initial_rate)}**; mutated detection: **{percent(mutated_rate)}**",
            f"- Post-adaptation detection: **{percent(adapted_rate)}**; measured gain: **{percent(gain)}**",
            "",
            "### Analyst next step",
            "Review the defense evidence lens before promoting a controlled learning result. This briefing uses synthetic research data and is not a live payment decision.",
        ])
        attack_story = "\n".join([
            "## Attack narrative",
            f"The active story begins with **{initial.get('attack_name', campaign_title)}**. It is evaluated in the payment digital twin before any defensive adaptation is recorded.",
            "",
            "### Progression",
            f"1. **V1 - controlled generation:** fidelity {percent(initial.get('fidelity', {}).get('overall_fidelity'))}; detection {percent(initial_rate)}.",
            f"2. **V2 - constrained mutation:** fidelity {percent(mutated.get('fidelity', {}).get('overall_fidelity'))}; detection {percent(mutated_rate)}.",
            f"3. **Defense update:** detection {percent(adapted_rate)} after adaptation.",
            "",
            "Each transition is emitted by the campaign workflow and retained in the activity trail.",
        ])
        defense = "\n".join([
            "## Defense evidence",
            f"The latest measured adaptation changed detection from **{percent(mutated_rate)}** to **{percent(adapted_rate)}**.",
            "",
            "### Decision discipline",
            "- Detection evidence is produced by the backend model, not the interface.",
            "- Fidelity is a synthetic/proxy measurement; no payment-network reference data is implied.",
            "- Review the evaluation workspace for the baseline, standard ML, and adaptive comparison.",
        ])
        audit_lines = [
            "## Workflow audit",
            f"- Engine: **{orchestration.get('engine', 'Deterministic campaign workflow')}**",
            f"- Workflow ID: `{orchestration.get('workflow_id', 'not available')}`",
            f"- Campaign: `{campaign.get('campaign_id', 'not available') if campaign else 'not available'}`",
            "",
            "### Latest recorded operations",
        ]
        audit_lines.extend(
            f"- **{event['event_type']}** — {event['summary']}" for event in latest_events
        )
        if not latest_events:
            audit_lines.append("- No operational events have been recorded. Run a controlled campaign to create an auditable trail.")

        return {
            "title": "MCVEGA analyst briefing",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "data_label": "Evidence-derived from current synthetic campaign, evaluation, and activity records.",
            "views": {
                "Executive brief": executive,
                "Attack story": attack_story,
                "Defense evidence": defense,
                "Workflow audit": "\n".join(audit_lines),
            },
        }

    def discover_threats(self) -> dict[str, Any]:
        if self._threats_cache is not None:
            return self._threats_cache
        hypotheses = [
            {
                "attack_id": "AGENT_INTENT_DRIFT_001",
                "name": "Agent Intent Drift",
                "objective": "Cause an authorized AI agent to execute an action outside the user's original intent.",
                "attack_vector": "Agent → Merchant → Payment",
                "signals": ["intent mismatch", "unusual merchant", "abnormal amount", "scope violation", "behavioral deviation"],
                "severity": "HIGH",
                "novelty": .87,
                "impact": .96,
                "feasibility": .74,
                "recommended_simulation": "Run the flagship agentic-payment campaign",
            },
            {
                "attack_id": "AI_IMPERSONATION_PAYMENT_001",
                "name": "GenAI Impersonation + Payment Manipulation",
                "objective": "Use a synthetic social context to redirect a legitimate payment action.",
                "attack_vector": "Identity → Social → Payment",
                "signals": ["identity mismatch", "new beneficiary", "approval timing", "amount deviation"],
                "severity": "HIGH",
                "novelty": .84,
                "impact": .88,
                "feasibility": .79,
                "recommended_simulation": "Blend identity and transaction primitives",
            },
            {
                "attack_id": "SYNTH_IDENTITY_DEVICE_GRAPH_001",
                "name": "Synthetic Identity + Device + Transaction Graph Attack",
                "objective": "Distribute risk across fabricated identities and shared infrastructure.",
                "attack_vector": "Identity → Device → Graph → Transaction",
                "signals": ["young account", "device reuse", "connected accounts", "graph risk"],
                "severity": "CRITICAL",
                "novelty": .90,
                "impact": .94,
                "feasibility": .62,
                "recommended_simulation": "Generate a connected cluster and propagate risk",
            },
        ]
        for hypothesis in hypotheses:
            hypothesis["rank"] = round((hypothesis["novelty"] + hypothesis["impact"] + hypothesis["feasibility"]) / 3, 3)
        raw_hypothesis = self.generation_provider.generate_json("threat_hypothesis", {"attack_id": "AGENT_INTENT_DRIFT_001", "objective": hypotheses[0]["objective"], "signals": hypotheses[0]["signals"], "synthetic_only": True})
        try:
            llm_hypothesis = LLMGenerationResult.model_validate(raw_hypothesis or {}).model_dump()
        except Exception:
            llm_hypothesis = {"source": "deterministic local provider", "validation": "fallback"}
        self._threats_cache = {
            "threats": sorted(hypotheses, key=lambda x: x["rank"], reverse=True),
            "taxonomy_count": len(TAXONOMY_BY_ID),
            "provider": self.generation_provider.provider_name,
            "llm_hypothesis": llm_hypothesis,
            "llm_status": self.llm_status(),
        }
        return self._threats_cache

    def generate(self, request: GenerateAttackRequest) -> dict[str, Any]:
        attack = TAXONOMY_BY_ID.get(request.attack_id)
        if not attack:
            raise KeyError(request.attack_id)
        scenario = self.generator.generate(attack, request)
        scenario["fidelity"] = score_fidelity(scenario, self.base_transactions)
        scenario["llm_evaluation"] = self.evaluator_provider.evaluate(scenario, generated_by=scenario.get("llm_generation", {}).get("provider", self.generation_provider.provider_name)).model_dump()
        self._attach_detection_summary(scenario)
        self.scenarios.append(scenario)
        self.store.put("scenarios", scenario["scenario_id"], scenario)
        self.record_activity(
            "ATTACK_SCENARIO_GENERATED",
            f"{scenario['attack_name']} generated and validated.",
            scenario["severity"],
            {"scenario_id": scenario["scenario_id"], "transactions": len(scenario["transactions"]), "fidelity": scenario["fidelity"]["overall_fidelity"]},
        )
        return scenario

    def detect_many(self, transactions: list[dict[str, Any]], model: str = "mcvega") -> list[dict[str, Any]]:
        return [self.detector.predict(tx, model) for tx in transactions]

    def _attach_detection_summary(self, scenario: dict[str, Any]) -> dict[str, Any]:
        decisions = self.detect_many(scenario.get("transactions", []))
        summary = {
            "total": len(decisions),
            "flagged": sum(1 for decision in decisions if decision["decision"] != "ALLOW"),
            "blocked": sum(1 for decision in decisions if decision["decision"] == "BLOCK"),
            "review": sum(1 for decision in decisions if decision["decision"] in {"REVIEW", "STEP_UP"}),
            "allowed": sum(1 for decision in decisions if decision["decision"] == "ALLOW"),
        }
        scenario["detection_summary"] = summary
        return summary

    def _lab_totals(self) -> tuple[int, int]:
        total = 0
        flagged = 0
        for scenario in self.scenarios:
            txs = scenario.get("transactions", [])
            summary = scenario.get("detection_summary")
            if not summary and txs:
                summary = self._attach_detection_summary(scenario)
            if summary:
                total += summary.get("total", len(txs))
                flagged += summary.get("flagged", 0)
            else:
                total += len(txs)
        return total, flagged

    def run_simulation(self, attack_id: str, scale: int, sophistication: int, target_population: str) -> dict[str, Any]:
        scenario = self.generate(GenerateAttackRequest(attack_id=attack_id, scale=scale, sophistication=sophistication, target_population=target_population))
        decisions = self.detect_many(scenario["transactions"])
        summary = {
            "blocked": sum(1 for d in decisions if d["decision"] == "BLOCK"),
            "review": sum(1 for d in decisions if d["decision"] in {"REVIEW", "STEP_UP"}),
            "allowed": sum(1 for d in decisions if d["decision"] == "ALLOW"),
            "average_risk": round(sum(d["risk_score"] for d in decisions) / max(1, len(decisions)), 4),
        }
        result = {"simulation_id": f"sim_{uuid.uuid4().hex[:10]}", "scenario": scenario, "decisions": decisions, "summary": summary, "status": "COMPLETED", "created_at": datetime.now(timezone.utc).isoformat()}
        self.store.put("simulations", result["simulation_id"], result)
        self.record_activity("DIGITAL_TWIN_SIMULATION", "Synthetic payment simulation completed.", "HIGH" if summary["blocked"] else "INFO", {"simulation_id": result["simulation_id"], **summary})
        return result

    def adapt(self, scenario_ids: list[str]) -> dict[str, Any]:
        selected = [s for s in self.scenarios if not scenario_ids or s["scenario_id"] in set(scenario_ids)]
        examples = [tx for scenario in selected for tx in scenario.get("transactions", [])]
        before = [self.detector.predict(tx) for tx in examples]
        before_rate = sum(d["decision"] != "ALLOW" for d in before) / max(1, len(before))
        self.detector.add_adaptive_examples(examples)
        after = [self.detector.predict(tx) for tx in examples]
        after_rate = sum(d["decision"] != "ALLOW" for d in after) / max(1, len(after))
        result = {
            "adaptation_id": f"adapt_{uuid.uuid4().hex[:10]}",
            "examples_added": len(examples),
            "model_version": self.detector.version,
            "before_detection_rate": round(before_rate, 4),
            "after_detection_rate": round(after_rate, 4),
            "adaptation_gain": round(after_rate - before_rate, 4),
            "status": "COMPLETED",
        }
        self.store.put("adaptations", result["adaptation_id"], result)
        self.record_activity("DEFENSE_ADAPTED", "Adaptive model retrained from controlled attack evidence.", "INFO", {"adaptation_id": result["adaptation_id"], "examples_added": result["examples_added"], "adaptation_gain": result["adaptation_gain"]})
        return result

    def evaluate(self, dataset_size: int = 1000) -> dict[str, Any]:
        data = self.base_transactions if dataset_size == len(self.base_transactions) else PaymentDigitalTwin(settings.random_seed).generate_transactions(dataset_size)
        result = evaluate_detectors(data, self.detector)
        scenario_decisions = {s["scenario_id"]: self.detect_many(s["transactions"]) for s in self.scenarios}
        result["attacks"] = attack_metrics(self.scenarios, scenario_decisions)
        if self.scenarios:
            fidelity_values = [s["fidelity"]["overall_fidelity"] for s in self.scenarios if s.get("fidelity")]
            result["fidelity"] = {"overall": round(sum(fidelity_values) / len(fidelity_values), 4) if fidelity_values else None, "scenarios": len(fidelity_values), "method": "Measured synthetic realism/fidelity proxy"}
        else:
            result["fidelity"] = {"overall": None, "scenarios": 0, "method": "Run a scenario to calculate fidelity"}
        result["evaluated_at"] = datetime.now(timezone.utc).isoformat()
        self.last_evaluation = result
        self.store.put("evaluations", result["evaluated_at"], result)
        self.record_activity("EVALUATION_COMPLETED", "Synthetic holdout evaluation completed.", "INFO", {"dataset_size": dataset_size, "f1": result["mcvega_adaptive"]["f1"], "false_positive_rate": result["mcvega_adaptive"]["false_positive_rate"]})
        return result

    def simulate_agentic(self, scenario: str) -> dict[str, Any]:
        base = {
            "transaction_id": f"agent_txn_{uuid.uuid4().hex[:8]}",
            "customer_id": "cust_target_042", "account_id": "acct_target_042", "card_id": "card_synth_042",
            "merchant_id": "merchant_electronics_909", "merchant_category": "electronics", "device_id": "device_agent_042",
            "agent_id": "ShoppingAgent-042", "intent_id": "intent_grocery_042", "channel": "agentic", "currency": "INR",
            "timestamp": datetime.now(timezone.utc).isoformat(), "is_fraud": scenario != "legitimate", "attack_type": "AGENT_INTENT_DRIFT_001" if scenario != "legitimate" else None,
            "amount": 120.0, "amount_deviation": 1.02, "velocity_1h": 1.0, "hour_deviation": .1, "merchant_novelty": .1,
            "account_age_days": 740, "identity_risk": .08, "device_novelty": .1, "connected_accounts": 1, "device_reuse": .08,
            "agent_authenticated": 1.0, "agent_authorized": 1.0, "permission_scope_ratio": .92, "intent_match": .94,
            "merchant_risk": .12, "cross_border": 0.0, "session_anomaly": .08, "graph_risk": .12,
        }
        if scenario in {"unauthorized", "impersonation"}:
            base.update(agent_authenticated=0.0, agent_authorized=0.0, intent_match=.05, identity_risk=.82, device_novelty=.88)
        elif scenario in {"compromised", "intent_drift", "permission_escalation", "merchant_manipulation"}:
            base.update(amount=1240.0, amount_deviation=6.2, merchant_novelty=.92, intent_match=.12, permission_scope_ratio=.38, merchant_risk=.74, session_anomaly=.86, graph_risk=.61)
            if scenario == "permission_escalation":
                base["agent_authorized"] = 0.0
            if scenario == "merchant_manipulation":
                base["merchant_category"] = "electronics"
        elif scenario == "anomalous_behavior":
            base.update(velocity_1h=11, hour_deviation=2.4, session_anomaly=.9, device_novelty=.62, merchant_novelty=.72)
        decision = self.detector.predict(base)
        result = {
            "agent": {"id": "ShoppingAgent-042", "authenticated": bool(base["agent_authenticated"]), "authorized": bool(base["agent_authorized"]), "permission_scope": "grocery purchases under INR 500", "issuer": "MCVEGA synthetic trust registry"},
            "user_intent": {"category": "grocery", "max_amount": 200, "time_window": "08:00–20:00 IST"},
            "observed_action": {"merchant": base["merchant_category"], "amount": base["amount"], "channel": "agentic"},
            "intent_match": base["intent_match"], "behavior_risk": round((base["session_anomaly"] + base["device_novelty"]) / 2, 4), "transaction_risk": decision["risk_score"], "decision": decision["decision"], "explanation": decision["top_signals"], "detection": decision,
        }
        self.record_activity("AGENTIC_DECISION", f"Agentic payment evaluated: {decision['decision']}.", "HIGH" if decision["decision"] == "BLOCK" else "INFO", {"scenario": scenario, "decision": decision["decision"], "risk_score": decision["risk_score"], "intent_match": base["intent_match"]})
        return result

    def _legacy_campaign(self, attack_id: str, sophistication: int) -> dict[str, Any]:
        discovery = self.discover_threats()
        initial = self.generate(GenerateAttackRequest(attack_id=attack_id, scale=10, sophistication=sophistication, target_population="agentic-capable customers"))
        first_decisions = self.detect_many(initial["transactions"])
        first_rate = sum(d["decision"] != "ALLOW" for d in first_decisions) / len(first_decisions)
        mutated = self.generate(GenerateAttackRequest(attack_id=attack_id, scale=10, sophistication=min(5, sophistication + 1), target_population="agentic-capable customers", mutation=True))
        mutated["parent_scenario_id"] = initial["scenario_id"]
        second_decisions = self.detect_many(mutated["transactions"])
        second_rate = sum(d["decision"] != "ALLOW" for d in second_decisions) / len(second_decisions)
        weak_signals = sorted({signal for d in second_decisions for signal in d["top_signals"]})[:5]
        adaptation = self.adapt([mutated["scenario_id"]])
        after_decisions = self.detect_many(mutated["transactions"])
        after_rate = sum(d["decision"] != "ALLOW" for d in after_decisions) / len(after_decisions)
        evaluation = self.evaluate(1000)
        campaign = {
            "campaign_id": f"campaign_{uuid.uuid4().hex[:10]}", "status": "COMPLETED", "attack_id": attack_id,
            "title": "Agent Intent Drift Attack" if attack_id == "AGENT_INTENT_DRIFT_001" else TAXONOMY_BY_ID[attack_id].name,
            "timeline": [
                {"step": 1, "label": "Discover threat", "status": "complete", "evidence": discovery["threats"][0]},
                {"step": 2, "label": "Generate attack", "status": "complete", "evidence": {"scenario_id": initial["scenario_id"], "fidelity": initial["fidelity"]["overall_fidelity"]}},
                {"step": 3, "label": "Create scenario", "status": "complete", "evidence": {"transactions": len(initial["transactions"]), "severity": initial["severity"]}},
                {"step": 4, "label": "Execute in digital twin", "status": "complete", "evidence": {"entities": self.twin.summary()}},
                {"step": 5, "label": "Blue Team detects", "status": "complete", "evidence": {"detection_rate": round(first_rate, 4)}},
                {"step": 6, "label": "Risk decision", "status": "complete", "evidence": {"decisions": first_decisions[:3]}},
                {"step": 7, "label": "Analyze weakness", "status": "complete", "evidence": {"signals_to_mutate": weak_signals}},
                {"step": 8, "label": "Mutate attack", "status": "complete", "evidence": {"scenario_id": mutated["scenario_id"], "fidelity": mutated["fidelity"]["overall_fidelity"]}},
                {"step": 9, "label": "Re-run", "status": "complete", "evidence": {"detection_rate": round(second_rate, 4)}},
                {"step": 10, "label": "Adapt defense", "status": "complete", "evidence": adaptation},
                {"step": 11, "label": "Show improved result", "status": "complete", "evidence": {"before": round(second_rate, 4), "after": round(after_rate, 4), "gain": round(after_rate - second_rate, 4), "model_version": self.detector.version}},
            ],
            "evolution": [
                {"version": "Attack V1", "detection_rate": round(first_rate, 4), "label": "initial"},
                {"version": "Attack V2", "detection_rate": round(second_rate, 4), "label": "mutated"},
                {"version": "Defense Update", "detection_rate": round(after_rate, 4), "label": "adapted"},
            ],
            "initial_scenario": initial, "mutated_scenario": mutated, "evaluation": evaluation,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.campaigns.append(campaign)
        self.store.put("campaigns", campaign["campaign_id"], campaign)
        self.record_activity("CAMPAIGN_COMPLETED", f"{campaign['title']} completed with adaptive defense evidence.", "HIGH", {"campaign_id": campaign["campaign_id"], "attack_id": attack_id, "adaptation_gain": campaign["evolution"][-1]["detection_rate"] - campaign["evolution"][1]["detection_rate"]})
        return campaign

    def campaign(self, attack_id: str, sophistication: int) -> dict[str, Any]:
        """Run the campaign through LangGraph, retaining a safe deterministic fallback."""
        try:
            campaign = LangGraphCampaignOrchestrator(self).run(attack_id, sophistication)
            self.campaigns.append(campaign)
            self.store.put("campaigns", campaign["campaign_id"], campaign)
            self.record_activity("CAMPAIGN_COMPLETED", f"{campaign['title']} completed through LangGraph orchestration.", "HIGH", {"campaign_id": campaign["campaign_id"], "workflow_id": campaign["orchestration"]["workflow_id"]})
            return campaign
        except Exception as exc:
            self.record_activity("WORKFLOW_FALLBACK", "LangGraph workflow failed; deterministic campaign fallback engaged.", "HIGH", {"error": str(exc)})
            return self._legacy_campaign(attack_id, sophistication)

    def dashboard(self) -> dict[str, Any]:
        evaluation = self.last_evaluation
        attacks, detected = self._lab_totals()
        fidelity = [s["fidelity"]["overall_fidelity"] for s in self.scenarios if s.get("fidelity")]
        latest_campaign = self.campaigns[-1] if self.campaigns else None
        return {
            "product": "MCVEGA", "title": "Adversarial Payment Intelligence", "tagline": "Discover the weakness. Evolve the defense.",
            "threat_level": "ELEVATED" if self.scenarios else "MONITORING", "attacks_generated": attacks, "attacks_detected": detected,
            "fidelity_score": round(sum(fidelity) / len(fidelity), 4) if fidelity else None,
            "detection_f1": evaluation["mcvega_adaptive"]["f1"] if evaluation else None,
            "false_positive_rate": evaluation["mcvega_adaptive"]["false_positive_rate"] if evaluation else None, "adaptation_gain": latest_campaign["evolution"][-1]["detection_rate"] - latest_campaign["evolution"][1]["detection_rate"] if latest_campaign else None,
            "active_simulations": len(self.store.values("simulations")), "digital_twin": self.twin.summary(), "last_campaign": latest_campaign,
            "data_label": "Synthetic payment data generated for research and demonstration.", "evaluation": evaluation,
            "llm": self.llm_status(),
        }

    def llm_status(self) -> dict[str, Any]:
        return {
            "enabled": settings.enable_llm,
            "demo_mode": settings.demo_mode,
            "generation": self.generation_provider.status(),
            "evaluation": self.evaluator_provider.status(),
            "independent_roles": self.generation_provider.provider_name != self.evaluator_provider.provider_name,
            "cost_control": "One cached generation + one cached critique per scenario; no LLM calls per transaction or prediction.",
        }
