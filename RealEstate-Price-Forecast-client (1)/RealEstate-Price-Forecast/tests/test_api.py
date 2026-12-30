import pytest
from fastapi.testclient import TestClient

from reprice.api import app
from reprice.config import ROOT, settings

pytestmark = pytest.mark.skipif(not (ROOT / settings.model_path).exists(), reason="модель не навчена")
client = TestClient(app)
OK = {"MedInc": 5.0, "HouseAge": 20, "AveRooms": 6, "AveBedrms": 1.1, "Population": 1200, "AveOccup": 3,
      "Latitude": 34.1, "Longitude": -118.3}


def test_meta():
    r = client.get("/api/meta").json()
    assert len(r["features"]) == 8


def test_predict_ok():
    r = client.post("/api/predict", json=OK)
    assert r.status_code == 200
    d = r.json()
    assert d["prediction"]["low_usd"] <= d["prediction"]["price_usd"] <= d["prediction"]["high_usd"]
    assert len(d["contributions"]) == 5


def test_predict_validation():
    bad = dict(OK, Latitude=10)
    assert client.post("/api/predict", json=bad).status_code == 422


def test_explain_stream_fallback(monkeypatch):
    import reprice.api as api
    real = api.stream_explanation
    monkeypatch.setattr(api, "stream_explanation", lambda facts: real(facts, url="http://127.0.0.1:1"))
    r = client.post("/api/explain", json=OK)
    assert r.status_code == 200 and "event: done" in r.text and "USD" in r.text


def test_analytics():
    assert client.get("/api/analytics").status_code == 200
