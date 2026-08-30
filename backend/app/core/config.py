from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_local_env() -> None:
    """Load the repository .env without logging or exposing secret values."""
    repo_root = Path(__file__).resolve().parents[3]
    env_path = repo_root / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key and key not in os.environ:
            os.environ[key] = value.strip('"').strip("'")


_load_local_env()


@dataclass(frozen=True)
class Settings:
    app_name: str = "MCVEGA"
    environment: str = os.getenv("ENVIRONMENT", "demo")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./mcvega.db")
    llm_provider: str = os.getenv("LLM_PROVIDER", "cerebras")
    cerebras_model: str = os.getenv("CEREBRAS_MODEL", "llama-3.3-70b")
    evaluator_provider: str = os.getenv("EVALUATOR_PROVIDER", "gemini")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    enable_llm: bool = os.getenv("ENABLE_LLM", "true").lower() in {"1", "true", "yes", "on"}
    demo_mode: bool = os.getenv("DEMO_MODE", "true").lower() in {"1", "true", "yes", "on"}
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    cerebras_api_key: str = os.getenv("CEREBRAS_API_KEY", "")
    llm_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "18"))
    random_seed: int = int(os.getenv("MCVEGA_SEED", "42"))
    # The UI is a separately served local app during the demo. Common local
    # ports are explicit; LAN origins can be added through CORS_ORIGINS.
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001",
        ).split(",")
        if origin.strip()
    )
    cors_origin_regex: str = os.getenv(
        "CORS_ORIGIN_REGEX",
        r"https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+):\d+",
    )


settings = Settings()
