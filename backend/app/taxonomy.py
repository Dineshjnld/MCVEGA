from __future__ import annotations

from typing import Any

from .schemas import AttackTaxonomyItem


def _item(
    attack_id: str,
    name: str,
    category: str,
    description: str,
    objective: str,
    severity: str,
    signals: list[str],
    steps: list[str],
    mutations: list[str],
    channels: list[str],
    novelty: float,
    impact: float,
    feasibility: float,
) -> AttackTaxonomyItem:
    return AttackTaxonomyItem(
        attack_id=attack_id,
        name=name,
        category=category,
        description=description,
        threat_objective=objective,
        prerequisites=["Synthetic test identity", "Synthetic payment instrument", "Digital twin scenario"],
        attack_steps=steps,
        required_signals=signals,
        expected_payment_behavior=["Context changes while the payment objective remains stable", "Atypical relationship between identity, device, merchant, or intent"],
        expected_fraud_signals=signals,
        severity=severity,
        realism_constraints=["Use synthetic entities only", "Preserve valid payment schema", "Maintain bounded amounts and timestamps", "Do not contact payment rails"],
        mutation_strategies=mutations,
        applicable_payment_channels=channels,
        novelty=novelty,
        impact=impact,
        feasibility=feasibility,
    )


def build_taxonomy() -> list[AttackTaxonomyItem]:
    common = ["card-not-present", "wallet", "agentic"]
    items = [
        _item("SYNTH_IDENTITY_001", "Synthetic Identity Fraud", "identity", "Blends fabricated identity attributes into a plausible account profile.", "Establish a trusted-looking account for later abuse.", "HIGH", ["identity inconsistency", "young account", "shared device", "graph risk"], ["assemble synthetic profile", "open account", "build benign history", "monetize or transfer value"], ["age the account", "reduce device reuse", "vary identity attributes"], common, .79, .86, .71),
        _item("ACCOUNT_TAKEOVER_001", "Account Takeover", "identity", "Uses a compromised session or device pattern to access an existing account.", "Move value or change account controls without the legitimate customer.", "CRITICAL", ["device novelty", "session anomaly", "location deviation", "velocity"], ["obtain session signal", "change context", "attempt payment", "evade step-up"], ["mimic time-of-day", "warm device", "split amounts"], common, .72, .92, .68),
        _item("AI_IMPERSONATION_001", "AI-Powered Impersonation", "social-engineering", "Simulates a high-quality identity or support interaction to influence a payment.", "Induce an authorized-looking payment or credential change.", "HIGH", ["new payee", "social context shift", "identity mismatch", "unusual channel"], ["establish persona", "create urgency", "request payment action", "redirect confirmation"], ["lower urgency", "use known merchant", "match language profile"], ["card-not-present", "bank-transfer"], .83, .84, .77),
        _item("GENAI_SOCIAL_001", "GenAI Social Engineering", "social-engineering", "Generates adaptive messages that exploit a customer's context.", "Override normal payment caution or approval behavior.", "HIGH", ["approval timing", "new merchant", "message-to-payment latency", "behavior deviation"], ["profile target", "generate pretext", "trigger approval", "complete payment"], ["vary timing", "remove urgency signal", "use recurring merchant"], ["card-not-present", "wallet"], .81, .78, .80),
        _item("DEEPFAKE_VOICE_001", "Deepfake / Voice Impersonation", "social-engineering", "Models a trusted voice or video interaction in the simulated approval path.", "Cause a customer or operator to approve a high-risk action.", "HIGH", ["voice-channel mismatch", "approval anomaly", "beneficiary novelty", "timing deviation"], ["simulate trusted contact", "request action", "create approval event", "execute payment"], ["reduce amount", "use familiar beneficiary", "add cooling-off delay"], ["card-not-present", "bank-transfer"], .76, .82, .63),
        _item("PAYMENT_MANIP_001", "Payment Manipulation", "transaction", "Changes amount, beneficiary, or payment context between intent and execution.", "Divert an otherwise authorized payment.", "CRITICAL", ["amount deviation", "beneficiary change", "intent mismatch", "scope violation"], ["capture intent", "alter payment context", "submit transaction", "suppress user visibility"], ["change one field at a time", "stay under amount threshold", "use familiar category"], common, .85, .94, .73),
        _item("MERCHANT_MANIP_001", "Merchant Manipulation", "merchant", "Uses merchant metadata, category, or interaction context to disguise a risky payment.", "Make a suspicious merchant appear consistent with the customer's intent.", "HIGH", ["merchant novelty", "category mismatch", "merchant risk", "graph proximity"], ["create or alter merchant context", "present offer", "route payment", "repeat with variants"], ["reuse category", "lower merchant risk", "use network neighbor"], common, .78, .81, .66),
        _item("VELOCITY_ABUSE_001", "Transaction Velocity Abuse", "transaction", "Executes many bounded payments to exploit aggregate controls.", "Extract value while staying below single-transaction thresholds.", "HIGH", ["velocity", "amount fragmentation", "session burst", "merchant spread"], ["establish session", "fan out payments", "rotate merchants", "cash out"], ["add delays", "vary merchants", "match normal cadence"], common, .68, .80, .85),
        _item("BEHAVIOR_MIMICRY_001", "Behavioral Mimicry", "behavioral", "Generates activity shaped like a customer's normal behavior while changing the objective.", "Evade behavioral anomaly detection.", "HIGH", ["subtle time deviation", "merchant sequence", "amount similarity", "objective mismatch"], ["learn profile", "imitate cadence", "introduce target payment", "repeat"], ["reduce distribution distance", "use common category", "spread sequence"], common, .87, .88, .69),
        _item("MULE_COLLUSION_001", "Mule / Collusion Network", "graph", "Coordinates synthetic accounts, devices, and merchants to move value through a network.", "Distribute risk and obscure the origin of funds.", "CRITICAL", ["shared device", "connected accounts", "merchant cluster", "risk propagation"], ["seed accounts", "connect entities", "route transactions", "rotate nodes"], ["add benign nodes", "limit edge reuse", "change merchant cluster"], common, .82, .93, .61),
        _item("CROSS_ACCOUNT_001", "Cross-account Attack", "graph", "Uses relationships across accounts to amplify a payment attack.", "Exploit trusted links or reused infrastructure.", "HIGH", ["shared IP", "device reuse", "account fan-out", "graph risk"], ["identify shared infrastructure", "probe accounts", "target weak node", "move laterally"], ["reduce fan-out", "alternate IP", "use time gaps"], common, .77, .86, .64),
        _item("CROSS_BORDER_001", "Cross-border Anomaly", "geography", "Combines otherwise valid activity with improbable location and currency context.", "Create a high-value payment outside expected geography.", "HIGH", ["country deviation", "impossible travel", "currency mismatch", "device change"], ["establish domestic pattern", "change location", "submit payment", "repeat from new region"], ["use nearby country", "lower amount", "preserve local hours"], ["card-not-present", "wallet"], .73, .79, .70),
        _item("CARD_TESTING_001", "Card Testing", "transaction", "Runs low-value authorization attempts to identify usable payment instruments.", "Validate instruments for subsequent abuse.", "MEDIUM", ["small amounts", "declines", "merchant spread", "velocity"], ["submit small authorization", "observe outcome", "rotate merchant", "escalate valid instrument"], ["vary small amounts", "slow cadence", "use one merchant"], common, .61, .74, .90),
        _item("BNPL_ABUSE_001", "BNPL Abuse", "transaction", "Combines identity, device, and purchase timing to exploit deferred-payment controls.", "Obtain goods or credit beyond legitimate affordability.", "HIGH", ["credit novelty", "identity risk", "basket anomaly", "velocity"], ["create profile", "make small purchases", "increase basket", "default or resell"], ["pace purchases", "vary baskets", "age device"], ["card-not-present", "wallet"], .74, .82, .72),
        _item("AGENT_INTENT_DRIFT_001", "Agent Intent Drift", "agentic-payment", "An authorized AI agent executes an action outside the user's original intent.", "Cause an agent to purchase outside amount, category, or time scope.", "CRITICAL", ["intent mismatch", "scope violation", "merchant novelty", "agent behavior deviation"], ["capture user intent", "alter agent or merchant context", "submit out-of-scope payment", "attempt confirmation bypass"], ["reduce amount deviation", "choose adjacent category", "stay within time window", "use known merchant"], ["agentic", "card-not-present", "wallet"], .91, .96, .74),
        _item("INTENT_MANIP_001", "Intent Manipulation", "agentic-payment", "Reinterprets a valid user request so the final payment changes materially.", "Exploit ambiguity between requested outcome and payment action.", "CRITICAL", ["intent ambiguity", "action mismatch", "amount deviation", "merchant mismatch"], ["parse request", "introduce ambiguous constraint", "select alternate action", "execute"], ["preserve category", "stay near amount", "alter only beneficiary"], ["agentic", "wallet"], .89, .92, .70),
        _item("UNAUTH_AGENT_001", "Unauthorized Agent Action", "agentic-payment", "A non-authorized or impersonated agent attempts to initiate a payment.", "Bypass agent identity and authorization controls.", "CRITICAL", ["agent authentication", "authorization failure", "scope violation", "agent novelty"], ["present agent identity", "request token or action", "submit payment", "retry under variants"], ["reuse known agent id", "lower action frequency", "use valid scope for first step"], ["agentic", "wallet"], .92, .97, .65),
        _item("MULTI_STAGE_001", "Multi-stage Attack", "multi-stage", "Sequences identity, behavior, and payment primitives to hide an end-to-end objective.", "Accumulate trust before executing a final high-risk action.", "CRITICAL", ["phase transition", "history break", "graph growth", "intent mismatch"], ["seed identity", "warm behavior", "create connections", "execute target payment"], ["extend warm-up", "add decoy actions", "change phase boundaries"], common, .88, .95, .58),
        _item("IDENTITY_DEVICE_TXN_001", "Identity + Device + Transaction Attack", "compound", "Combines identity inconsistencies with device novelty and transaction anomalies.", "Make a coordinated attack appear as independent weak signals.", "CRITICAL", ["identity risk", "device novelty", "amount deviation", "graph risk"], ["create identity", "introduce device", "build transaction context", "execute"], ["separate signal timing", "lower each deviation", "rotate devices"], common, .90, .94, .62),
        _item("ADAPTIVE_MUTATING_001", "Adaptive / Mutating Attack", "adversarial", "Iteratively changes observable signals in response to defense feedback.", "Minimize detection while preserving the attack objective.", "CRITICAL", ["detection degradation", "signal suppression", "sequence preservation", "objective persistence"], ["run attack", "observe detection", "select weak signals", "mutate and rerun"], ["change timing", "smooth amount", "reduce graph edges", "mimic behavior"], common, .95, .98, .60),
    ]
    items.extend([
        _item("AI_IMPERSONATION_PAYMENT_001", "GenAI Impersonation + Payment Manipulation", "compound-social", "Combines synthetic social context with a changed payment amount or beneficiary.", "Redirect a legitimate-looking approval into a materially different payment.", "CRITICAL", ["identity mismatch", "new beneficiary", "approval timing", "amount deviation", "behavior deviation"], ["create synthetic trusted context", "change payment context", "trigger approval", "submit altered payment"], ["use a familiar merchant", "lower amount deviation", "match normal approval timing"], ["card-not-present", "wallet"], .91, .94, .70),
        _item("SYNTH_IDENTITY_DEVICE_GRAPH_001", "Synthetic Identity + Device + Transaction Graph Attack", "compound-graph", "Combines a fabricated identity, reused device infrastructure, and linked payment activity.", "Distribute an attack across a suspicious graph cluster until value is extracted.", "CRITICAL", ["young account", "device reuse", "connected accounts", "graph risk", "amount deviation"], ["create synthetic identity", "attach device and account", "connect merchant relationships", "execute transaction path"], ["add benign nodes", "space edge reuse", "age the identity", "smooth amounts"], common, .93, .96, .60),
        _item("AGENTIC_PAYMENT_ABUSE_001", "Agentic Payment Abuse", "agentic-payment", "Abuses machine-initiated payment authority while keeping the agent identity superficially valid.", "Turn agent convenience and machine speed into an unauthorized payment path.", "CRITICAL", ["agent identity", "authorization", "permission scope", "intent match", "action timing"], ["establish agent context", "obtain or imitate authorization", "change the action", "submit a payment outside policy"], ["use a valid agent identity", "stay near the permission boundary", "split the action across steps"], ["agentic", "wallet"], .94, .97, .67),
    ])
    return items


TAXONOMY = build_taxonomy()
TAXONOMY_BY_ID = {item.attack_id: item for item in TAXONOMY}


def taxonomy_as_dicts() -> list[dict[str, Any]]:
    return [item.model_dump() for item in TAXONOMY]
