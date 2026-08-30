from __future__ import annotations

import hashlib
import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..core.config import settings
from ..schemas import LLMEvaluationResult

logger = logging.getLogger(__name__)


class ProviderError(RuntimeError):
    """Raised internally when a remote model cannot return a valid response."""


class ResponseCache:
    """Small in-process cache that keeps demo reruns within a small API-call budget."""

    def __init__(self, ttl_seconds: int = 900):
        self.ttl_seconds = ttl_seconds
        self._values: dict[str, tuple[float, dict[str, Any]]] = {}

    def _key(self, provider: str, task: str, context: dict[str, Any]) -> str:
        encoded = json.dumps({"provider": provider, "task": task, "context": context}, sort_keys=True, default=str).encode()
        return hashlib.sha256(encoded).hexdigest()

    def get(self, provider: str, task: str, context: dict[str, Any]) -> dict[str, Any] | None:
        key = self._key(provider, task, context)
        value = self._values.get(key)
        if not value or time.time() - value[0] > self.ttl_seconds:
            return None
        return dict(value[1])

    def put(self, provider: str, task: str, context: dict[str, Any], value: dict[str, Any]) -> None:
        self._values[self._key(provider, task, context)] = (time.time(), dict(value))


class LLMProvider(ABC):
    provider_name = "unknown"

    def __init__(self, model: str, api_key: str = "", enabled: bool = True, timeout: float = 18):
        self.model = model
        self.api_key = api_key
        self.enabled = enabled
        self.timeout = timeout
        self.cache = ResponseCache()
        self.last_error: str | None = None

    @property
    def configured(self) -> bool:
        return bool(self.enabled and self.api_key)

    @abstractmethod
    def generate_json(self, task: str, context: dict[str, Any]) -> dict[str, Any] | None:
        raise NotImplementedError

    def status(self) -> dict[str, Any]:
        return {"provider": self.provider_name, "model": self.model, "configured": self.configured, "enabled": self.enabled, "last_error": self.last_error, "mode": "remote" if self.configured else "deterministic fallback"}


class MockProvider(LLMProvider):
    provider_name = "mock"

    def __init__(self, model: str = "local-deterministic", **kwargs: Any):
        super().__init__(model=model, api_key="", enabled=True, timeout=0)

    def generate_json(self, task: str, context: dict[str, Any]) -> dict[str, Any] | None:
        attack_id = context.get("attack_id", "AGENT_INTENT_DRIFT_001")
        if task in {"attack_plan", "threat_hypothesis"}:
            return {"attack_id": attack_id, "objective": context.get("objective", "preserve the attack objective while reducing observable signals"), "target_signals": context.get("signals", ["intent mismatch", "device novelty", "velocity"]), "mutation_strategy": "smooth timing and amount while retaining objective", "source": "deterministic local provider"}
        if task == "scenario_generation":
            return {"attack_id": attack_id, "generation_note": "Deterministic constraints generated the payment rows; this provider supplies a bounded narrative plan.", "source": "deterministic local provider"}
        return {"source": "deterministic local provider", "task": task}


class CerebrasProvider(LLMProvider):
    """Primary generator using Cerebras' compatible chat-completions API surface."""

    provider_name = "cerebras"
    base_url = "https://api.cerebras.ai/v1/chat/completions"

    def generate_json(self, task: str, context: dict[str, Any]) -> dict[str, Any] | None:
        cached = self.cache.get(self.provider_name, task, context)
        if cached:
            return cached
        if not self.configured:
            return None
        request_body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are MCVEGA's Cerebras red-team generator. Return only valid JSON. Generate bounded defensive payment-security research content for a synthetic digital twin. Never provide real credentials, PANs, targets, or payment-rail instructions."},
                {"role": "user", "content": json.dumps({"task": task, "context": context}, sort_keys=True)},
            ],
            "temperature": .2,
            "response_format": {"type": "json_object"},
        }
        try:
            data = self._post(request_body)
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            result = json.loads(content) if isinstance(content, str) else content
            if not isinstance(result, dict):
                raise ProviderError("Cerebras returned a non-object JSON response")
            self.cache.put(self.provider_name, task, context, result)
            return result
        except (ProviderError, HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError, KeyError, IndexError) as exc:
            self.last_error = str(exc)
            logger.warning("Cerebras generation failed; deterministic fallback will be used: %s", exc)
            return None

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        request = Request(self.base_url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"}, method="POST")
        with urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode())


class GeminiProvider(LLMProvider):
    """Independent evaluator using Google's official Gemini generateContent API."""

    provider_name = "gemini"
    base_url = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def evaluate(self, scenario: dict[str, Any], generated_by: str = "cerebras") -> LLMEvaluationResult:
        task = "scenario_critique"
        context = {"attack_id": scenario.get("attack_id"), "objective": scenario.get("objective"), "severity": scenario.get("severity"), "expected_signals": scenario.get("expected_signals"), "transactions": scenario.get("transactions", [])[:3], "behavior_sequence": scenario.get("behavior_sequence", []), "generated_by": generated_by}
        cached = self.cache.get(self.provider_name, task, context)
        if cached:
            return LLMEvaluationResult.model_validate(cached)
        result = self._remote_evaluate(context) if self.configured else None
        if result is None:
            result = self._fallback_evaluate(scenario)
        try:
            validated = LLMEvaluationResult.model_validate({**result, "provider": self.provider_name, "model": self.model, "qualitative": True})
        except Exception as exc:
            self.last_error = f"Gemini response validation failed: {exc}"
            logger.warning("Gemini critique schema validation failed; local evaluator will be used: %s", exc)
            validated = LLMEvaluationResult.model_validate({**self._fallback_evaluate(scenario), "provider": self.provider_name, "model": self.model, "qualitative": True})
        self.cache.put(self.provider_name, task, context, validated.model_dump())
        return validated

    def generate_json(self, task: str, context: dict[str, Any]) -> dict[str, Any] | None:
        # Gemini is intentionally not used for generation. This avoids role confusion.
        return None

    def _remote_evaluate(self, context: dict[str, Any]) -> dict[str, Any] | None:
        body = {
            "contents": [{"role": "user", "parts": [{"text": "You are MCVEGA's independent Gemini evaluator. Critique this synthetic payment attack generated by another provider. Return only JSON matching the requested fields. These are qualitative evaluator scores, not empirical ML metrics. Never add operational fraud instructions.\n" + json.dumps(context, sort_keys=True)}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
                "responseSchema": {"type": "OBJECT", "properties": {"novelty_score": {"type": "NUMBER"}, "realism_score": {"type": "NUMBER"}, "coherence_score": {"type": "NUMBER"}, "payment_relevance_score": {"type": "NUMBER"}, "severity": {"type": "STRING", "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"]}, "strengths": {"type": "ARRAY", "items": {"type": "STRING"}}, "weaknesses": {"type": "ARRAY", "items": {"type": "STRING"}}, "recommendation": {"type": "STRING"}}, "required": ["novelty_score", "realism_score", "coherence_score", "payment_relevance_score", "severity", "strengths", "weaknesses", "recommendation"]},
            },
        }
        url = self.base_url.format(model=self.model) + f"?key={self.api_key}"
        try:
            request = Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode())
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
        except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError, KeyError, IndexError) as exc:
            self.last_error = str(exc)
            logger.warning("Gemini critique failed; qualitative local evaluator will be used: %s", exc)
            return None

    def _fallback_evaluate(self, scenario: dict[str, Any]) -> dict[str, Any]:
        signals = scenario.get("expected_signals", [])
        transaction_count = len(scenario.get("transactions", []))
        score = min(1.0, .55 + .04 * len(signals) + .01 * min(transaction_count, 10))
        return {"novelty_score": round(min(1, .65 + .02 * len(signals)), 2), "realism_score": round(score, 2), "coherence_score": .92 if scenario.get("attack_steps") else .65, "payment_relevance_score": .95 if scenario.get("transactions") else .55, "severity": scenario.get("severity", "MEDIUM"), "strengths": ["Structured payment context", "Bounded synthetic entities", "Observable attack signals"], "weaknesses": ["Evaluation is qualitative without external reference corpus", "Synthetic distribution may not represent production traffic"], "recommendation": "Preserve the objective while testing whether the defense remains sensitive to intent, identity, and graph context."}


def build_generation_provider() -> LLMProvider:
    if settings.llm_provider.lower() == "cerebras":
        return CerebrasProvider(settings.cerebras_model, settings.cerebras_api_key, settings.enable_llm, settings.llm_timeout_seconds)
    return MockProvider()


def build_evaluator_provider() -> GeminiProvider:
    return GeminiProvider(settings.gemini_model, settings.gemini_api_key, settings.enable_llm, settings.llm_timeout_seconds)
