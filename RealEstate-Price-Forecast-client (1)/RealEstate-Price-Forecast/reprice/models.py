"""Кандидати-моделі, метрики, навчання, інтервальний прогноз."""
from __future__ import annotations

from dataclasses import dataclass

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from reprice.data import MODEL_FEATURES, USD, add_features

MAIN = "HistGradientBoosting"


def candidates(seed: int = 42) -> dict:
    return {
        "Базовий (середнє)": DummyRegressor(strategy="mean"),
        "Лінійна регресія (Ridge)": Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))]),
        "Random Forest": RandomForestRegressor(n_estimators=250, min_samples_leaf=2, n_jobs=-1, random_state=seed),
        MAIN: HistGradientBoostingRegressor(max_iter=500, learning_rate=0.06, max_leaf_nodes=31,
                                            l2_regularization=1.0, early_stopping=True,
                                            validation_fraction=0.1, random_state=seed),
    }


def metrics(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    mape = float(np.mean(np.abs((y_true - y_pred) / np.maximum(y_true, 1e-6))))
    return {
        "mae_usd": float(mean_absolute_error(y_true, y_pred) * USD),
        "rmse_usd": float(np.sqrt(mean_squared_error(y_true, y_pred)) * USD),
        "r2": float(r2_score(y_true, y_pred)),
        "mape": mape,
    }


@dataclass
class PriceModel:
    """Основна модель + квантильні моделі для 80 % інтервалу."""
    point: object
    lo: object
    hi: object
    medians: dict
    train_mean: float

    def predict_frame(self, X: pd.DataFrame) -> np.ndarray:
        return self.point.predict(X[MODEL_FEATURES])

    def predict_one(self, raw: dict) -> dict:
        X = add_features(pd.DataFrame([raw]))[MODEL_FEATURES]
        p = float(self.point.predict(X)[0])
        lo = float(self.lo.predict(X)[0])
        hi = float(self.hi.predict(X)[0])
        lo, hi = min(lo, p), max(hi, p)
        return {"price_usd": p * USD, "low_usd": lo * USD, "high_usd": hi * USD}

    def save(self, path: str) -> None:
        joblib.dump(self, path)

    @staticmethod
    def load(path: str) -> "PriceModel":
        return joblib.load(path)


def fit_price_model(X_train, y_train, seed: int = 42) -> PriceModel:
    point = candidates(seed)[MAIN].fit(X_train, y_train)
    q = dict(max_iter=300, learning_rate=0.06, early_stopping=True, validation_fraction=0.1, random_state=seed)
    lo = HistGradientBoostingRegressor(loss="quantile", quantile=0.1, **q).fit(X_train, y_train)
    hi = HistGradientBoostingRegressor(loss="quantile", quantile=0.9, **q).fit(X_train, y_train)
    med = {c: float(X_train[c].median()) for c in X_train.columns}
    return PriceModel(point, lo, hi, med, float(y_train.mean()))
