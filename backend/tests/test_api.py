from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_and_taxonomy_routes():
    assert client.get("/api/health").json()["synthetic_only"] is True
    response = client.get("/api/attacks")
    assert response.status_code == 200
    assert len(response.json()["taxonomy"]) >= 20


def test_generate_agentic_and_graph_routes():
    generated = client.post("/api/attacks/generate", json={"attack_id": "AGENT_INTENT_DRIFT_001", "scale": 3, "sophistication": 3}).json()
    assert generated["scenario_id"]
    assert generated["fidelity"]["overall_fidelity"] >= 0
    agentic = client.post("/api/agentic/simulate", json={"scenario": "intent_drift"}).json()
    assert agentic["decision"] == "BLOCK"
    graph = client.get("/api/graph/ShoppingAgent-042").json()
    assert graph["nodes"]


def test_campaign_route_runs_closed_loop():
    response = client.post("/api/campaign/run", json={"attack_id": "AGENT_INTENT_DRIFT_001", "sophistication": 3})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert len(body["timeline"]) == 11
    assert body["evolution"][-1]["detection_rate"] >= body["evolution"][1]["detection_rate"]
