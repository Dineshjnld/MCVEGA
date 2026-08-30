from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .core.logging import configure_logging
from .core.config import settings
from .schemas import (
    AdaptRequest, AgenticRequest, BatchDetectionRequest, CampaignRequest, DetectionRequest,
    EvaluationRequest, GenerateAttackRequest, MutationRequest, SimulationRequest,
)
from .services.orchestrator import MCVEGAService
from .taxonomy import TAXONOMY_BY_ID, taxonomy_as_dicts

configure_logging()
service = MCVEGAService()
app = FastAPI(title="MCVEGA API", version="0.1.0", description="Synthetic adversarial payment-security laboratory")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "mcvega-api", "synthetic_only": True, "model_version": service.detector.version}


@app.get("/api/dashboard")
def dashboard() -> dict[str, Any]:
    return service.dashboard()


@app.get("/api/activity")
def activity(limit: int = 8) -> dict[str, Any]:
    return service.activity_feed(limit)


@app.get("/api/live-analysis")
def live_analysis() -> dict[str, Any]:
    return service.live_analysis()


@app.get("/api/briefing")
def briefing() -> dict[str, Any]:
    return service.analyst_briefing()


@app.get("/api/llm/status")
def llm_status() -> dict[str, Any]:
    return service.llm_status()


@app.get("/api/threats")
def threats() -> dict[str, Any]:
    return service.discover_threats()


@app.post("/api/threats/discover")
def discover() -> dict[str, Any]:
    return service.discover_threats()


@app.get("/api/attacks")
def attacks() -> dict[str, Any]:
    return {"taxonomy": taxonomy_as_dicts(), "scenarios": service.scenarios}


@app.post("/api/attacks/generate")
def generate(request: GenerateAttackRequest) -> dict[str, Any]:
    try:
        return service.generate(request)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown attack id: {request.attack_id}")


@app.post("/api/attacks/{attack_id}/mutate")
def mutate(attack_id: str, request: MutationRequest) -> dict[str, Any]:
    try:
        return service.generate(GenerateAttackRequest(attack_id=attack_id, scale=12, sophistication=request.generation, mutation=True))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown attack id: {attack_id}")


@app.post("/api/simulations/run")
def run_simulation(request: SimulationRequest) -> dict[str, Any]:
    try:
        return service.run_simulation(request.attack_id, request.scale, request.sophistication, request.target_population)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown attack id: {request.attack_id}")


@app.get("/api/simulations/{simulation_id}")
def get_simulation(simulation_id: str) -> dict[str, Any]:
    result = service.store.get("simulations", simulation_id)
    if not result:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return result


@app.post("/api/detection/predict")
def predict(request: DetectionRequest) -> dict[str, Any]:
    return service.detector.predict(request.transaction, request.model)


@app.post("/api/detection/batch")
def batch_predict(request: BatchDetectionRequest) -> dict[str, Any]:
    decisions = service.detect_many(request.transactions, request.model)
    return {"decisions": decisions, "count": len(decisions)}


@app.post("/api/defense/adapt")
def adapt(request: AdaptRequest) -> dict[str, Any]:
    return service.adapt(request.scenario_ids)


@app.get("/api/evaluation/metrics")
def metrics() -> dict[str, Any]:
    return service.last_evaluation or service.evaluate(1000)


@app.post("/api/evaluation/run")
def evaluation(request: EvaluationRequest) -> dict[str, Any]:
    return service.evaluate(request.dataset_size)


@app.get("/api/graph/{entity_id}")
def graph(entity_id: str) -> dict[str, Any]:
    return service.twin.graph(entity_id)


@app.post("/api/agentic/simulate")
def agentic(request: AgenticRequest) -> dict[str, Any]:
    return service.simulate_agentic(request.scenario)


@app.post("/api/campaign/run")
def campaign(request: CampaignRequest) -> dict[str, Any]:
    if request.attack_id not in TAXONOMY_BY_ID:
        raise HTTPException(status_code=404, detail=f"Unknown attack id: {request.attack_id}")
    return service.campaign(request.attack_id, request.sophistication)
