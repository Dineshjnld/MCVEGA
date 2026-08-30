from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


Decision = Literal["ALLOW", "STEP_UP", "REVIEW", "BLOCK"]


class AttackTaxonomyItem(BaseModel):
    attack_id: str
    name: str
    category: str
    description: str
    threat_objective: str
    prerequisites: list[str]
    attack_steps: list[str]
    required_signals: list[str]
    expected_payment_behavior: list[str]
    expected_fraud_signals: list[str]
    severity: str
    realism_constraints: list[str]
    mutation_strategies: list[str]
    applicable_payment_channels: list[str]
    novelty: float = Field(ge=0, le=1)
    impact: float = Field(ge=0, le=1)
    feasibility: float = Field(ge=0, le=1)


class GenerateAttackRequest(BaseModel):
    attack_id: str = "AGENT_INTENT_DRIFT_001"
    scale: int = Field(default=12, ge=1, le=1000)
    sophistication: int = Field(default=3, ge=1, le=5)
    target_population: str = "mixed"
    mutation: bool = False


class MutationRequest(BaseModel):
    generation: int = Field(default=2, ge=2, le=10)


class DetectionRequest(BaseModel):
    transaction: dict[str, Any]
    model: str = "mcvega"


class BatchDetectionRequest(BaseModel):
    transactions: list[dict[str, Any]]
    model: str = "mcvega"


class SimulationRequest(BaseModel):
    attack_id: str = "AGENT_INTENT_DRIFT_001"
    scale: int = Field(default=12, ge=1, le=1000)
    sophistication: int = Field(default=3, ge=1, le=5)
    target_population: str = "mixed"


class AdaptRequest(BaseModel):
    scenario_ids: list[str] = Field(default_factory=list)


class EvaluationRequest(BaseModel):
    dataset_size: int = Field(default=1000, ge=200, le=100000)


class AgenticRequest(BaseModel):
    scenario: Literal[
        "legitimate", "unauthorized", "compromised", "intent_drift",
        "permission_escalation", "merchant_manipulation", "impersonation",
        "anomalous_behavior"
    ] = "intent_drift"


class CampaignRequest(BaseModel):
    attack_id: str = "AGENT_INTENT_DRIFT_001"
    sophistication: int = Field(default=3, ge=1, le=5)


class LLMEvaluationResult(BaseModel):
    """Qualitative evaluator output; deliberately separate from empirical ML metrics."""

    novelty_score: float = Field(ge=0, le=1)
    realism_score: float = Field(ge=0, le=1)
    coherence_score: float = Field(ge=0, le=1)
    payment_relevance_score: float = Field(ge=0, le=1)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendation: str
    provider: str = "gemini"
    model: str = ""
    qualitative: bool = True


class LLMGenerationResult(BaseModel):
    """Allowlisted planning fields extracted from untrusted generator JSON."""

    attack_id: str = ""
    objective: str = ""
    target_signals: list[str] = Field(default_factory=list)
    mutation_strategy: str = ""
    generation_note: str = ""
    source: str = ""


class AttackScenario(BaseModel):
    """Validated envelope for deterministic or provider-assisted scenarios."""

    scenario_id: str
    attack_id: str
    attack_name: str
    category: str
    objective: str
    identity: dict[str, Any]
    agent: dict[str, Any] | None = None
    merchant: dict[str, Any]
    transactions: list[dict[str, Any]] = Field(min_length=1)
    behavior_sequence: list[str] = Field(min_length=1)
    intent: dict[str, Any] | None = None
    attack_steps: list[str] = Field(min_length=1)
    expected_signals: list[str] = Field(min_length=1)
    severity: str
    sophistication: int = Field(ge=1, le=5)
    mutation: bool = False
    status: str = "GENERATED"
    created_at: str
    fidelity: dict[str, Any] | None = None
    llm_generation: dict[str, Any] | None = None
    llm_evaluation: LLMEvaluationResult | None = None
