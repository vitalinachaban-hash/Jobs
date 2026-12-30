"""REST API + SSE: прогноз ціни, пояснення, аналітика."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from reprice.config import ROOT, settings
from reprice.data import BOUNDS, FEATURE_UA, RAW_FEATURES, USD
from reprice.explain import local_contributions
from reprice.llm import build_facts, stream_explanation
from reprice.models import PriceModel

app = FastAPI(title="Прогнозування цін на нерухомість")
_MODEL: PriceModel | None = None


def get_model() -> PriceModel:
    global _MODEL
    if _MODEL is None:
        p = ROOT / settings.model_path
        if not p.exists():
            raise HTTPException(503, "Модель не навчена: виконайте scripts/train.py")
        _MODEL = PriceModel.load(str(p))
    return _MODEL


class House(BaseModel):
    MedInc: float = Field(ge=0.4, le=15.1)
    HouseAge: float = Field(ge=1, le=52)
    AveRooms: float = Field(ge=0.8, le=20)
    AveBedrms: float = Field(ge=0.3, le=6)
    Population: float = Field(ge=3, le=36000)
    AveOccup: float = Field(ge=0.7, le=12)
    Latitude: float = Field(ge=32.5, le=42.0)
    Longitude: float = Field(ge=-124.4, le=-114.3)

    def raw(self) -> dict:
        return {k: getattr(self, k) for k in RAW_FEATURES}


def _analyse(h: House) -> dict:
    pm = get_model()
    raw = h.raw()
    pred = pm.predict_one(raw)
    contrib = local_contributions(pm, raw)
    typical = float(pm.predict_one({c: pm.medians[c] for c in RAW_FEATURES})["price_usd"])
    facts = build_facts(raw, pred, contrib, typical)
    return {"prediction": pred, "contributions": contrib, "typical_usd": typical, "facts": facts}


@app.get("/api/meta")
def meta():
    pm = get_model()
    return {"features": [{"name": f, "label": FEATURE_UA[f], "min": BOUNDS[f][0], "max": BOUNDS[f][1],
                          "default": round(pm.medians[f], 2)} for f in RAW_FEATURES]}


@app.post("/api/predict")
def predict(h: House):
    r = _analyse(h)
    return {k: r[k] for k in ("prediction", "contributions", "typical_usd")}


@app.post("/api/explain")
def explain(h: House):
    facts = _analyse(h)["facts"]

    def gen():
        for chunk in stream_explanation(facts):
            yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else None


@app.get("/api/analytics")
def analytics():
    return {"metrics": _read_json(ROOT / "models" / "metrics.json"),
            "llm": _read_json(ROOT / "models" / "llm_timing.json")}


(ROOT / "models").mkdir(exist_ok=True)
(ROOT / "docs" / "zapiska" / "fig").mkdir(parents=True, exist_ok=True)
app.mount("/fig", StaticFiles(directory=ROOT / "docs" / "zapiska" / "fig"), name="fig")
app.mount("/models", StaticFiles(directory=ROOT / "models"), name="models")
app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
