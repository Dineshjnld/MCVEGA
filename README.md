# MCVEGA

## Adversarial Payment Intelligence

**Discover the weakness. Evolve the defense.**

MCVEGA is a defensive AI/ML laboratory built for the Mastercard Innovation Challenge 2026. It identifies emerging GenAI-powered payment attack hypotheses, generates structured adversarial scenarios, executes them inside a synthetic payment digital twin, detects them with transaction + behavior + identity + graph + agentic signals, and feeds observed weaknesses back into the defense.

MCVEGA is not an official Mastercard product and does not use Mastercard proprietary data.

## Problem

Static fraud rules and one-shot classifiers are brittle when an attacker can adapt behavior, impersonate a user, manipulate an agent, or distribute signals across a network. A useful security system needs an executable red team, a measurable blue team, and a feedback loop that tests resilience after the attacker changes.

## What is implemented

`IDENTIFY → GENERATE → SIMULATE → ATTACK → DETECT → MITIGATE → ADAPT → REPEAT`

- Threat discovery cards with novelty, impact, feasibility, attack vector, signals, and recommended simulations.
- Twenty structured attack families with prerequisites, steps, expected behavior/signals, realism constraints, mutation strategies, and payment channels.
- Cerebras-first Attack Planner, Transaction Generator, Behavioral Mutation, Identity Mutation, Agentic Attack, and Adversarial Mutation agents. If Cerebras is unavailable or no key is configured, deterministic local generation remains available.
- Payment digital twin with customers, accounts, cards, merchants, devices, agents, intents, transactions, and graph relationships.
- Synthetic transaction datasets at 1K, 10K, and 100K rows.
- Random Forest detector with 20 contextual features plus deterministic authorization and intent guardrails.
- Risk decisions: `ALLOW`, `STEP_UP`, `REVIEW`, `BLOCK`, with confidence, explanation, and top signals.
- Fidelity engine with measurable distribution, behavior, graph, temporal, sequence, constraint, and feature-realism components.
- Mutation/adaptation loop that adds generated attack examples and retrains a versioned defense.
- Agentic-payment lab for authenticated/authorized agents, permission scope, user intent, observed action, intent match, and behavior risk.
- Evaluation engine with holdout Precision, Recall, F1, ROC-AUC, PR-AUC, FPR, FNR, confusion matrix, attack diversity, detection rate, mutation count, fidelity, and resilience metrics.
- Independent Gemini qualitative critique of each generated scenario, with structured Pydantic validation, response caching, and deterministic fallback. Qualitative evaluator scores are separate from empirical ML metrics.
- SQLite persistence schema for the required payment-security entities and run artifacts.
- React + TypeScript command center with a focused operational dashboard, live backend activity feed, threat intelligence, attack lab, digital twin, blue team, agentic lab, and evaluation pages.
- LangGraph-orchestrated adversarial campaigns: typed workflow state, explicit Red Team / Blue Team nodes, node-level audit events, workflow IDs, and deterministic fallback.

## Architecture

```text
Threat discovery → attack taxonomy → generation agents → payment digital twin
       ↑                                                       ↓
       └── weakness analysis ← adaptive defense ← decision ← blue team
                                          ↑
                              fidelity + evaluation evidence
```

The LLM router assigns roles explicitly: Cerebras is the primary high-value generator and Gemini is the independent evaluator/critic. `ENABLE_LLM=true` with missing keys automatically uses deterministic local fallbacks. Remote output is treated as untrusted narrative/planning context, validated with Pydantic, and never directly executed. No LLM is called per transaction or per prediction; each scenario uses at most one cached generation and one cached critique.

## Run locally

### Backend

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/seed_data.py
python -m uvicorn backend.app.main:app --reload --port 8000
```

### Frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>. The API is available at <http://localhost:8000/docs>.

### Docker

```bash
docker compose up
```

## Demo flow

1. Open Overview.
2. Click **Run controlled campaign**.
3. Watch live telemetry, analyst briefing, and operational activity update as each backend stage completes.
4. The campaign discovers `Agent Intent Drift`, generates a scenario, executes it, detects the out-of-scope purchase, mutates timing/amount/context signals, reruns, adapts the model, and reruns again.
5. Open Live loop for the auditable timeline.
6. Open Agentic security lab and switch among legitimate, compromised, unauthorized, permission escalation, merchant manipulation, and anomalous behavior.
7. Open Evaluation center to run the actual synthetic holdout comparison.

## Attack families

Synthetic Identity Fraud; Account Takeover; AI-Powered Impersonation; GenAI Social Engineering; Deepfake / Voice Impersonation; Payment Manipulation; Merchant Manipulation; Transaction Velocity Abuse; Behavioral Mimicry; Mule / Collusion Network; Cross-account Attack; Cross-border Anomaly; Card Testing; BNPL Abuse; Agentic Payment Abuse via Agent Intent Drift; Intent Manipulation; Unauthorized Agent Action; Multi-stage Attack; Identity + Device + Transaction Attack; Adaptive / Mutating Attack.

## Fidelity methodology

The Fidelity Engine calculates a synthetic realism/fidelity proxy because no real payment reference data is available. It compares generated and twin reference amount distributions, behavior distributions, temporal deviation, graph risk, sequence completeness, schema/constraint compliance, and feature presence. The UI labels these values explicitly as proxies; they are not Mastercard benchmarks.

## Evaluation and results

Metrics are intentionally not hardcoded. The API runs a seeded holdout evaluation against synthetic data and stores the result. The UI shows `—`/not yet evaluated before a run. Campaign-level resilience compares detection before mutation, after mutation, and after adaptation.

## Safety and limitations

- All identities, cards, IPs, merchants, and transactions are synthetic.
- No payment gateway, card network, bank, real credential, or external fraud target is contacted.
- The current SQLite store is a demo persistence layer, not a multi-tenant production event store.
- Remote Cerebras and Gemini calls are optional; external model calls are not required by the demo. Keys are backend-only and never exposed to the frontend.
- Fidelity is a proxy until a governed, privacy-preserving reference corpus is available.
- Production deployment would add feature-store freshness guarantees, model governance, drift monitoring, human review workflows, privacy controls, and hardware-backed agent/intent attestations.

## Project structure

```text
backend/app/        FastAPI API, agents, digital twin, detection, fidelity, evaluation
frontend/           React + TypeScript (Vite) command center
scripts/             seed, train, evaluate, and demo entry points
docs/                architecture, threat model, evaluation, demo script
```

## License

MIT. Built for the Mastercard Innovation Challenge 2026; not an official Mastercard product.
