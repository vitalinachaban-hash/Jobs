"""Завантаження, очищення та підготовка ознак (California Housing, перепис 1990 р.)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from reprice.config import ROOT, settings

TARGET = "MedHouseVal"          # медіанна вартість житла в блоці, у сотнях тисяч USD
USD = 100_000

RAW_FEATURES = ["MedInc", "HouseAge", "AveRooms", "AveBedrms", "Population", "AveOccup",
                "Latitude", "Longitude"]

# опис для інтерфейсу та LLM
FEATURE_UA = {
    "MedInc": "медіанний дохід мешканців (десятки тис. USD)",
    "HouseAge": "медіанний вік будинків (роки)",
    "AveRooms": "середня кількість кімнат",
    "AveBedrms": "середня кількість спалень",
    "Population": "населення кварталу",
    "AveOccup": "середня кількість мешканців на домогосподарство",
    "Latitude": "географічна широта",
    "Longitude": "географічна довгота",
    "BedroomRatio": "частка спалень серед кімнат",
    "RoomsPerPerson": "кімнат на мешканця",
    "DistLA": "відстань до центру Лос-Анджелеса (км)",
    "DistSF": "відстань до центру Сан-Франциско (км)",
    "DistCoast": "відстань до узбережжя (км, оцінка)",
}

CITIES = {"LA": (34.05, -118.24), "SF": (37.77, -122.42)}

# межі правдоподібності для API та очищення викидів
BOUNDS = {
    "MedInc": (0.4, 15.1), "HouseAge": (1, 52), "AveRooms": (0.8, 20), "AveBedrms": (0.3, 6),
    "Population": (3, 36000), "AveOccup": (0.7, 12), "Latitude": (32.5, 42.0), "Longitude": (-124.4, -114.3),
}


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi, dl = p2 - p1, np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def load_raw(path: str | None = None) -> pd.DataFrame:
    p = ROOT / (path or settings.data_path)
    return pd.read_csv(p)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Видаляє екстремальні викиди в ознаках; цільову змінну не обрізаємо (цензура 5.0 описується окремо)."""
    mask = (df["AveRooms"] < 20) & (df["AveBedrms"] < 6) & (df["AveOccup"] < 12) & (df["Population"] < 36000)
    return df.loc[mask].reset_index(drop=True)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["BedroomRatio"] = out["AveBedrms"] / out["AveRooms"]
    out["RoomsPerPerson"] = out["AveRooms"] / out["AveOccup"]
    out["DistLA"] = haversine_km(out["Latitude"], out["Longitude"], *CITIES["LA"])
    out["DistSF"] = haversine_km(out["Latitude"], out["Longitude"], *CITIES["SF"])
    # груба оцінка відстані до узбережжя: лінія між точками узбережжя (SD – LA – SF – Mendocino)
    coast = np.array([[32.7, -117.2], [34.0, -118.5], [35.4, -120.9], [37.0, -122.2], [37.8, -122.5], [39.4, -123.8]])
    d = np.min([haversine_km(out["Latitude"], out["Longitude"], la, lo) for la, lo in coast], axis=0)
    out["DistCoast"] = d
    return out


MODEL_FEATURES = RAW_FEATURES + ["BedroomRatio", "RoomsPerPerson", "DistLA", "DistSF", "DistCoast"]


def prepare(df: pd.DataFrame | None = None):
    """Повертає (X, y) після очищення й інженерії ознак."""
    df = clean(load_raw() if df is None else df)
    df = add_features(df)
    return df[MODEL_FEATURES], df[TARGET]


def split(X, y, seed: int | None = None, test_size: float = 0.2):
    return train_test_split(X, y, test_size=test_size, random_state=settings.seed if seed is None else seed)
