"""Пояснюваність: глобальна (permutation importance) та локальна (заміщення ознак медіаною)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from reprice.data import FEATURE_UA, MODEL_FEATURES, RAW_FEATURES, USD, add_features
from reprice.models import PriceModel

# похідні ознаки обчислюються з вхідних, тому при заміщенні групуємо їх разом
GROUPS = {
    "MedInc": ["MedInc"], "HouseAge": ["HouseAge"],
    "Rooms": ["AveRooms", "AveBedrms", "AveOccup", "BedroomRatio", "RoomsPerPerson"],
    "Population": ["Population"],
    "Location": ["Latitude", "Longitude", "DistLA", "DistSF", "DistCoast"],
}
GROUP_UA = {"MedInc": "дохід мешканців", "HouseAge": "вік будинків",
            "Rooms": "житлові характеристики (кімнати, спальні, щільність)", "Population": "населення кварталу",
            "Location": "розташування (координати, відстань до міст і узбережжя)"}


def global_importance(model, X_test, y_test, n_repeats: int = 5, seed: int = 42):
    r = permutation_importance(model, X_test, y_test, n_repeats=n_repeats, random_state=seed,
                               scoring="neg_mean_absolute_error", n_jobs=-1)
    pairs = sorted(zip(MODEL_FEATURES, r.importances_mean * USD, r.importances_std * USD), key=lambda t: -t[1])
    return [{"feature": f, "mae_increase_usd": float(m), "std": float(s)} for f, m, s in pairs]


def local_contributions(pm: PriceModel, raw: dict) -> list[dict]:
    """Внесок групи ознак: різниця прогнозу для введеного об'єкта і для «типового» (медіани навчальної вибірки)."""
    base = pd.DataFrame([{c: pm.medians[c] for c in RAW_FEATURES}])
    row = pd.DataFrame([raw])
    full = float(pm.point.predict(add_features(row)[MODEL_FEATURES])[0])
    out = []
    for g, cols in GROUPS.items():
        tmp = row.copy()
        for c in cols:
            if c in RAW_FEATURES:
                tmp[c] = base[c].iloc[0]
        val = float(pm.point.predict(add_features(tmp)[MODEL_FEATURES])[0])
        out.append({"group": g, "label": GROUP_UA[g], "delta_usd": (full - val) * USD})
    out.sort(key=lambda d: -abs(d["delta_usd"]))
    return out


def feature_note(name: str) -> str:
    return FEATURE_UA.get(name, name)
