# MCVEGA threat model

## Scope

MCVEGA models adversarial behavior against synthetic customers, accounts, cards, merchants, devices, IPs, agents, intents, and transactions. It is a defensive test harness and does not model real accounts or execute external actions.

## Adversaries

- Synthetic identity operator: creates plausible identity history and later changes objective.
- Session or device hijacker: changes the execution context around a trusted account.
- GenAI impersonator: simulates social context, voice, or support interactions.
- Merchant or intermediary manipulator: changes the payment context or beneficiary.
- Agentic attacker: causes an AI agent to exceed user intent or permission scope.
- Networked operator: distributes activity across mules, shared devices, IPs, and merchants.
- Adaptive attacker: observes detection feedback and suppresses high-weight signals.

## Defenses

The detector combines transaction, behavioral, identity, graph, agent, and intent features. Policy guardrails explicitly reject failed agent authentication, authorization failures, and severe intent mismatch. The adaptation loop tests whether retraining improves detection on the mutated scenario.

## Safety constraints

Synthetic identifiers use reserved documentation IP ranges and generated IDs. No real PAN, credential, payment request, beneficiary, or external endpoint is created. Any future provider integration must preserve these isolation boundaries.
