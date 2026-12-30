"""Налаштування з .env."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct-2507-q4_K_M")
    llm_timeout: float = float(os.getenv("LLM_TIMEOUT", "60"))
    model_path: str = os.getenv("MODEL_PATH", "models/price_model.joblib")
    data_path: str = os.getenv("DATA_PATH", "data/california_housing.csv")
    seed: int = int(os.getenv("SEED", "42"))


settings = Settings()
