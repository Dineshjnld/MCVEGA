from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from ..schemas import GenerateAttackRequest
from ..taxonomy import TAXONOMY_BY_ID


class CampaignState(TypedDict, total=False):
    workflow_id: str
    attack_id: str
    sophistication: int
    discovery: dict[str, Any]
    initial: dict[str, Any]
    mutated: dict[str, Any]
    first_decisions: list[dict[str, Any]]
    second_decisions: list[dict[str, Any]]
    first_rate: float
    second_rate: float
    after_rate: float
    weak_signals: list[str]
    adaptation: dict[str, Any]
    evaluation: dict[str, Any]
    trace: list[dict[str, Any]]
    campaign: dict[str, Any]


class LangGraphCampaignOrchestrator:
    """Runs the controlled adversarial loop as an inspectable LangGraph state machine."""

    def __init__(self, service: Any) -> None:
        self.service = service
        self.graph = self._build_graph()

    def _trace(self, state: CampaignState, node: str, summary: str, severity: str = "INFO") -> list[dict[str, Any]]:
        event = {
            "node": node,
            "summary": summary,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.service.record_activity(
            "LANGGRAPH_NODE",
            summary,
            severity,
            {"workflow_id": state["workflow_id"], "node": node},
        )
        return [*state.get("trace", []), event]

    def _discover(self, state: CampaignState) -> dict[str, Any]:
        discovery = self.service.discover_threats()
        return {"discovery": discovery, "trace": self._trace(state, "discover_threat", "LangGraph: threat hypothesis ranked for controlled simulation.", "HIGH")}

    def _generate_initial(self, state: CampaignState) -> dict[str, Any]:
        scenario = self.service.generate(GenerateAttackRequest(
            attack_id=state["attack_id"], scale=10, sophistication=state["sophistication"],
            target_population="agentic-capable customers",
        ))
        return {"initial": scenario, "trace": self._trace(state, "generate_initial", "LangGraph: initial adversarial scenario generated and validated.", scenario["severity"])}

    def _detect_initial(self, state: CampaignState) -> dict[str, Any]:
        decisions = self.service.detect_many(state["initial"]["transactions"])
        rate = sum(decision["decision"] != "ALLOW" for decision in decisions) / max(1, len(decisions))
        return {"first_decisions": decisions, "first_rate": rate, "trace": self._trace(state, "detect_initial", "LangGraph: Blue Team scored the initial attack inside the digital twin.")}

    def _mutate(self, state: CampaignState) -> dict[str, Any]:
        scenario = self.service.generate(GenerateAttackRequest(
            attack_id=state["attack_id"], scale=10, sophistication=min(5, state["sophistication"] + 1),
            target_population="agentic-capable customers", mutation=True,
        ))
        scenario["parent_scenario_id"] = state["initial"]["scenario_id"]
        return {"mutated": scenario, "trace": self._trace(state, "mutate_attack", "LangGraph: attacker mutation generated within policy constraints.", scenario["severity"])}

    def _detect_mutation(self, state: CampaignState) -> dict[str, Any]:
        decisions = self.service.detect_many(state["mutated"]["transactions"])
        rate = sum(decision["decision"] != "ALLOW" for decision in decisions) / max(1, len(decisions))
        weak_signals = sorted({signal for decision in decisions for signal in decision["top_signals"]})[:5]
        return {"second_decisions": decisions, "second_rate": rate, "weak_signals": weak_signals, "trace": self._trace(state, "measure_weakness", "LangGraph: mutation weakness measured from detector evidence.", "HIGH")}

    def _adapt(self, state: CampaignState) -> dict[str, Any]:
        adaptation = self.service.adapt([state["mutated"]["scenario_id"]])
        after = self.service.detect_many(state["mutated"]["transactions"])
        after_rate = sum(decision["decision"] != "ALLOW" for decision in after) / max(1, len(after))
        return {"adaptation": adaptation, "after_rate": after_rate, "trace": self._trace(state, "adapt_defense", "LangGraph: defense retrained from measured adversarial evidence.")}

    def _evaluate(self, state: CampaignState) -> dict[str, Any]:
        evaluation = self.service.evaluate(1000)
        return {"evaluation": evaluation, "trace": self._trace(state, "evaluate_resilience", "LangGraph: resilience holdout evaluation completed.")}

    def _finalize(self, state: CampaignState) -> dict[str, Any]:
        title = "Agent Intent Drift Attack" if state["attack_id"] == "AGENT_INTENT_DRIFT_001" else TAXONOMY_BY_ID[state["attack_id"]].name
        campaign = {
            "campaign_id": f"campaign_{uuid.uuid4().hex[:10]}",
            "status": "COMPLETED",
            "attack_id": state["attack_id"],
            "title": title,
            "timeline": [
                {"step": 1, "label": "Discover threat", "status": "complete", "evidence": state["discovery"]["threats"][0]},
                {"step": 2, "label": "Generate attack", "status": "complete", "evidence": {"scenario_id": state["initial"]["scenario_id"], "fidelity": state["initial"]["fidelity"]["overall_fidelity"]}},
                {"step": 3, "label": "Execute in digital twin", "status": "complete", "evidence": {"transactions": len(state["initial"]["transactions"]), "entities": self.service.twin.summary()}},
                {"step": 4, "label": "Blue Team detects", "status": "complete", "evidence": {"detection_rate": round(state["first_rate"], 4)}},
                {"step": 5, "label": "Risk decision", "status": "complete", "evidence": {"decisions": state["first_decisions"][:3]}},
                {"step": 6, "label": "Analyze weakness", "status": "complete", "evidence": {"signals_to_mutate": state["weak_signals"]}},
                {"step": 7, "label": "Mutate attack", "status": "complete", "evidence": {"scenario_id": state["mutated"]["scenario_id"], "fidelity": state["mutated"]["fidelity"]["overall_fidelity"]}},
                {"step": 8, "label": "Re-run mutation", "status": "complete", "evidence": {"detection_rate": round(state["second_rate"], 4)}},
                {"step": 9, "label": "Adapt defense", "status": "complete", "evidence": state["adaptation"]},
                {"step": 10, "label": "Evaluate resilience", "status": "complete", "evidence": {"before": round(state["second_rate"], 4), "after": round(state["after_rate"], 4)}},
                {"step": 11, "label": "Show improved result", "status": "complete", "evidence": {"before": round(state["second_rate"], 4), "after": round(state["after_rate"], 4), "model_version": self.service.detector.version}},
            ],
            "evolution": [
                {"version": "Attack V1", "detection_rate": round(state["first_rate"], 4), "label": "initial"},
                {"version": "Attack V2", "detection_rate": round(state["second_rate"], 4), "label": "mutated"},
                {"version": "Defense Update", "detection_rate": round(state["after_rate"], 4), "label": "adapted"},
            ],
            "initial_scenario": state["initial"],
            "mutated_scenario": state["mutated"],
            "evaluation": state["evaluation"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "orchestration": {"engine": "LangGraph StateGraph", "workflow_id": state["workflow_id"], "nodes": state["trace"]},
        }
        return {"campaign": campaign, "trace": self._trace(state, "finalize_campaign", "LangGraph: campaign evidence persisted and ready for analyst review.")}

    def _build_graph(self) -> Any:
        builder = StateGraph(CampaignState)
        builder.add_node("discover_threat", self._discover)
        builder.add_node("generate_initial", self._generate_initial)
        builder.add_node("detect_initial", self._detect_initial)
        builder.add_node("mutate_attack", self._mutate)
        builder.add_node("measure_weakness", self._detect_mutation)
        builder.add_node("adapt_defense", self._adapt)
        builder.add_node("evaluate_resilience", self._evaluate)
        builder.add_node("finalize_campaign", self._finalize)
        builder.add_edge(START, "discover_threat")
        builder.add_edge("discover_threat", "generate_initial")
        builder.add_edge("generate_initial", "detect_initial")
        builder.add_edge("detect_initial", "mutate_attack")
        builder.add_edge("mutate_attack", "measure_weakness")
        builder.add_edge("measure_weakness", "adapt_defense")
        builder.add_edge("adapt_defense", "evaluate_resilience")
        builder.add_edge("evaluate_resilience", "finalize_campaign")
        builder.add_edge("finalize_campaign", END)
        return builder.compile()

    def run(self, attack_id: str, sophistication: int) -> dict[str, Any]:
        workflow_id = f"wf_{uuid.uuid4().hex[:10]}"
        self.service.active_workflow.update({
            "workflow_id": workflow_id,
            "attack_id": attack_id,
            "status": "RUNNING",
            "stage": "discover_threat",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        state = self.graph.invoke({"workflow_id": workflow_id, "attack_id": attack_id, "sophistication": sophistication, "trace": []})
        return state["campaign"]
