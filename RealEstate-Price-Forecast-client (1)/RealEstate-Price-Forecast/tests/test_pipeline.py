import numpy as np
import pandas as pd
import pytest

from reprice.data import MODEL_FEATURES, RAW_FEATURES, add_features, clean, haversine_km, load_raw, prepare, split
from reprice.explain import local_contributions
from reprice.llm import build_facts, template_explanation
from reprice.models import candidates, fit_price_model, metrics


@pytest.fixture(scope="module")
def small():
    X, y = prepare()
    X, y = X.sample(3000, random_state=1), y.loc[X.sample(3000, random_state=1).index]
    return split(X, y)


def test_haversine_la_sf():
    d = haversine_km(34.05, -118.24, 37.77, -122.42)
    assert 540 < float(d) < 570


def test_clean_removes_outliers():
    df = load_raw()
    c = clean(df)
    assert len(c) < len(df) and c["AveRooms"].max() < 20


def test_features_shape_and_no_nan():
    X, y = prepare()
    assert list(X.columns) == MODEL_FEATURES and len(X) == len(y)
    assert not X.isna().any().any()


def test_add_features_ratio():
    row = pd.DataFrame([{"MedInc": 5, "HouseAge": 20, "AveRooms": 6, "AveBedrms": 1.2, "Population": 1000,
                         "AveOccup": 3, "Latitude": 34.0, "Longitude": -118.0}])
    r = add_features(row)
    assert r["BedroomRatio"].iloc[0] == pytest.approx(0.2)
    assert r["RoomsPerPerson"].iloc[0] == pytest.approx(2.0)


def test_metrics_perfect():
    m = metrics([1, 2, 3], [1, 2, 3])
    assert m["mae_usd"] == 0 and m["r2"] == 1


def test_models_beat_baseline(small):
    Xtr, Xte, ytr, yte = small
    c = candidates(0)
    base = metrics(yte, c["Базовий (середнє)"].fit(Xtr, ytr).predict(Xte))
    gb = metrics(yte, c["HistGradientBoosting"].fit(Xtr, ytr).predict(Xte))
    assert gb["mae_usd"] < base["mae_usd"] * 0.7 and gb["r2"] > 0.6


def test_price_model_interval_and_contributions(small):
    Xtr, Xte, ytr, yte = small
    pm = fit_price_model(Xtr, ytr, 0)
    raw = {k: float(Xte.iloc[0][k]) for k in RAW_FEATURES}
    p = pm.predict_one(raw)
    assert p["low_usd"] <= p["price_usd"] <= p["high_usd"]
    contrib = local_contributions(pm, raw)
    assert {c["group"] for c in contrib} == {"MedInc", "HouseAge", "Rooms", "Population", "Location"}
    typical = pm.predict_one({k: pm.medians[k] for k in RAW_FEATURES})["price_usd"]
    facts = build_facts(raw, p, contrib, typical)
    text = template_explanation(facts)
    assert "USD" in text and "інтервал" in text
