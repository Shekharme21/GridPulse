
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health():

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


def test_grid():

    response = client.get("/api/grid")

    assert response.status_code == 200

    assert len(response.json()) == 8


def test_dashboard():

    response = client.get("/")

    assert response.status_code == 200


def test_empty_report():

    response = client.post(
        "/api/analyze",
        json={"report": ""}
    )

    assert response.status_code == 422


def test_missing_report():

    response = client.post(
        "/api/analyze",
        json={}
    )

    assert response.status_code == 422

def test_live_dashboard():

    response = client.get("/live")

    assert response.status_code == 200

    assert "GridPulse" in response.text


def test_live_javascript():

    response = client.get("/static/live.js")

    assert response.status_code == 200


def test_live_stylesheet():

    response = client.get("/static/live.css")

    assert response.status_code == 200


def test_audio_worklet():

    response = client.get(
        "/static/pcm-worklet.js"
    )

    assert response.status_code == 200


def test_live_feature_configuration():

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json()["live_voice_enabled"] is True

