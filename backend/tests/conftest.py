"""Keep unit/API tests deterministic and offline even when a developer has .env keys."""

import os

os.environ["ENABLE_LLM"] = "false"
os.environ.setdefault("DEMO_MODE", "true")
