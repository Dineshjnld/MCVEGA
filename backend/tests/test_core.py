from backend.app.agents.generators import AttackGenerator
from backend.app.agents.providers import CerebrasProvider, GeminiProvider, MockProvider, build_generation_provider
from backend.app.detection.model import DefenseModel
from backend.app.fidelity.engine import score_fidelity
from backend.app.schemas import GenerateAttackRequest
from backend.app.simulation.digital_twin import PaymentDigitalTwin
from backend.app.taxonomy import TAXONOMY, TAXONOMY_BY_ID


def test_taxonomy_is_structured_and_complete():
    assert len(TAXONOMY) >= 20
    assert len(TAXONOMY_BY_ID) == len(TAXONOMY)
    for attack in TAXONOMY:
        assert attack.attack_id and attack.attack_steps and attack.required_signals
        assert attack.realism_constraints and attack.mutation_strategies


def test_digital_twin_generates_labeled_transactions():
    twin = PaymentDigitalTwin(7)
    rows = twin.generate_transactions(200)
    assert len(rows) == 200
    assert sum(1 for row in rows if row["is_fraud"]) > 0
    assert all(row["transaction_id"].startswith("txn_") for row in rows)
    assert twin.summary()["customers"] == 250


def test_attack_generator_and_fidelity_are_computed():
    twin = PaymentDigitalTwin(42)
    reference = twin.generate_transactions(200)
    scenario = AttackGenerator(42).generate(TAXONOMY_BY_ID["AGENT_INTENT_DRIFT_001"], GenerateAttackRequest(scale=8))
    fidelity = score_fidelity(scenario, reference)
    assert len(scenario["transactions"]) == 8
    assert 0 <= fidelity["overall_fidelity"] <= 1
    assert fidelity["metric_label"].startswith("Synthetic")


def test_detector_returns_risk_decision_and_can_adapt():
    twin = PaymentDigitalTwin(42)
    base = twin.generate_transactions(300)
    detector = DefenseModel(42)
    detector.base_transactions = base
    detector.fit(base)
    scenario = AttackGenerator(42).generate(TAXONOMY_BY_ID["AGENT_INTENT_DRIFT_001"], GenerateAttackRequest(scale=5))
    before = [detector.predict(tx) for tx in scenario["transactions"]]
    assert all(set(["risk_score", "fraud_probability", "decision", "top_signals"]).issubset(row) for row in before)
    detector.add_adaptive_examples(scenario["transactions"])
    after = [detector.predict(tx) for tx in scenario["transactions"]]
    assert detector.version != "mcvega-v0"
    assert sum(row["decision"] != "ALLOW" for row in after) >= sum(row["decision"] != "ALLOW" for row in before)


def test_agentic_intent_guardrail():
    tx = {"transaction_id": "x", "amount": 1240, "amount_deviation": 6.2, "merchant_category": "electronics", "agent_authenticated": 1, "agent_authorized": 1, "intent_match": .12, "merchant_novelty": .9}
    detector = DefenseModel(42)
    decision = detector.predict(tx)
    assert decision["decision"] == "BLOCK"
    assert any("Intent" in signal for signal in decision["top_signals"])


def test_llm_roles_have_safe_fallbacks_without_keys():
    generation = build_generation_provider()
    evaluator = GeminiProvider("gemini-test", api_key="", enabled=True)
    assert generation.provider_name == "cerebras"
    assert generation.configured is False
    plan = MockProvider().generate_json("attack_plan", {"attack_id": "X"})
    assert plan and plan["source"] == "deterministic local provider"
    critique = evaluator.evaluate({"attack_id": "X", "severity": "HIGH", "transactions": [{}], "expected_signals": ["velocity"], "attack_steps": ["test"]})
    assert critique.provider == "gemini"
    assert critique.qualitative is True


def test_cerebras_json_is_cached_and_malformed_gemini_falls_back():
    generator = CerebrasProvider("test-model", api_key="test-key", enabled=True)
    calls = []
    generator._post = lambda body: calls.append(body) or {"choices": [{"message": {"content": '{"attack_id":"X","source":"cerebras"}'}}]}
    context = {"attack_id": "X", "synthetic_only": True}
    first = generator.generate_json("attack_plan", context)
    second = generator.generate_json("attack_plan", context)
    assert first == second and len(calls) == 1
    evaluator = GeminiProvider("test-model", api_key="test-key", enabled=True)
    evaluator._remote_evaluate = lambda context: {"novelty_score": "not-a-number"}
    critique = evaluator.evaluate({"attack_id": "X", "severity": "HIGH", "transactions": [{}], "expected_signals": ["velocity"], "attack_steps": ["test"]})
    assert critique.qualitative is True and critique.provider == "gemini"
