# MCVEGA two-minute demo script

**0:00 — thesis.** “MCVEGA builds the attack, then builds the defense. Every result here is synthetic and isolated.”

**0:15 — command center.** Point to the Identify → Generate → Simulate → Attack → Detect → Mitigate → Adapt loop.

**0:25 — run campaign.** Launch Agent Intent Drift. The agent is authenticated and authorized for groceries under INR 500, but the observed action is a INR 1,240 electronics purchase.

**0:45 — decision intelligence.** Show intent mismatch, scope violation, new merchant, amount deviation, and device/context risk. The transaction is blocked.

**1:00 — mutation.** The Adversarial Mutation agent smooths timing, amount, device, and merchant signals while preserving the objective. Detection degrades; this is measured, not narrated.

**1:20 — adaptation.** Generated mutated examples are added and the model is retrained. The same variant is rerun and recovery is shown in the resilience chart.

**1:40 — agentic lab.** Switch to compromised or unauthorized. Show why authentication alone does not prove that the action matches user intent.

**1:55 — evaluation.** Open Evaluation center and run the holdout comparison. Emphasize that the dashboard never prints fabricated metrics.

**Provider note.** The default demo runs without keys using deterministic local fallback. With `CEREBRAS_API_KEY` and `GEMINI_API_KEY`, the same campaign uses Cerebras for bounded generation context and Gemini for one independent scenario critique; neither provider is called per transaction.
