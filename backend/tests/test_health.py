from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_capabilities_are_honest():
    response = client.get("/api/v1/capabilities")
    assert response.status_code == 200
    capabilities = response.json()["capabilities"]
    assert capabilities["map_workspace"] == (
        "frontend local GeoJSON viewer; browser-only, not server-backed"
    )
    assert capabilities["stac_catalogue"] == "planned"


def test_ready_reports_database_error_without_exposing_configuration(monkeypatch):
    def unavailable_engine(*args, **kwargs):
        raise RuntimeError("connection refused")

    monkeypatch.setattr("app.main.create_engine", unavailable_engine)
    response = client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["database"] == "unavailable"
    assert "terranexus" not in body["detail"].lower()
