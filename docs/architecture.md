# MCVEGA architecture

## Runtime boundaries

The web client calls a local FastAPI service. The service owns the digital twin, attack generation, detector, fidelity measurements, evaluation, and campaign state. SQLite stores run artifacts and provides the required domain schema. No service has a network path to a payment rail.

## LLM router

The primary generation provider is Cerebras at `https://api.cerebras.ai/v1/chat/completions`, using its compatible chat-completions HTTP surface. Cerebras can provide bounded JSON planning/generation context for threat hypotheses, attack scenarios, agentic attacks, and mutations. Gemini uses Google's official `generateContent` API as an independent evaluator and returns a Pydantic-validated qualitative critique. Generator and evaluator roles are separate by configuration and status checks.

The deterministic generator remains authoritative for entity IDs, amounts, timestamps, constraints, and transaction rows. A provider response cannot become executable data without passing validation. Provider errors, malformed JSON, timeouts, disabled LLMs, or missing keys fall back locally and are surfaced through `/api/llm/status`.

## Data flow

1. `Threat discovery` ranks hypotheses using novelty, impact, feasibility, and attack signals.
2. `Attack taxonomy` provides a typed contract for prerequisites, steps, constraints, and mutation strategies.
3. `Generation agents` produce JSON-like scenario objects using seeded deterministic generators.
4. `Digital twin` supplies realistic synthetic relationships and a reference distribution.
5. `Red Team` executes generated transactions in memory only.
6. `Blue Team` derives contextual features, runs Random Forest risk scoring, and applies authorization/intent policy guardrails.
7. `Explainability` returns reasons and top signals for every decision.
8. `Fidelity` calculates measurable synthetic proxy scores.
9. `Adversarial feedback` mutates observable signals, reruns the scenario, adds generated examples, and retrains a new model version.
10. `Evaluation` reports holdout classification, attack, fidelity, and resilience metrics.

## Agentic payment model

The agentic path treats authentication, authorization, permission scope, user intent, observed action, and intent match as first-class payment features. A valid identity is not sufficient: a compromised but authenticated agent that changes a grocery intent into a high-value electronics payment is blocked by policy and model evidence.
