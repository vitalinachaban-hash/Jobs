"""LLM-пояснювач прогнозу (Ollama) з шаблонним резервом. LLM отримує лише факти моделі."""
from __future__ import annotations

import json
from typing import Iterator

import httpx

from reprice.config import settings

SYSTEM_PROMPT = (
    "Ти — аналітик ринку нерухомості. Пояснюй українською мовою, 3–6 речень, простими словами. "
    "Використовуй ЛИШЕ надані факти: не вигадуй чисел, районів чи чинників, яких немає у фактах. "
    "«price» — прогнозована медіанна вартість житла в кварталі (USD), «low»–«high» — 80 % інтервал, "
    "«typical» — прогноз для типового кварталу вибірки. «drivers» — чинники, що підвищують (delta > 0) "
    "або знижують (delta < 0) ціну відносно типового кварталу. Не згадуй назви полів JSON — "
    "називай чинники словами з поля label. Наприкінці коротко зазнач, що прогноз статистичний і має похибку."
)


def build_facts(raw: dict, pred: dict, contributions: list[dict], typical_usd: float) -> dict:
    drivers = [{"label": c["label"], "delta": round(c["delta_usd"], -2)} for c in contributions[:4]]
    return {
        "input": {k: round(float(v), 2) for k, v in raw.items()},
        "price": round(pred["price_usd"], -2), "low": round(pred["low_usd"], -2),
        "high": round(pred["high_usd"], -2), "typical": round(typical_usd, -2),
        "drivers": drivers,
    }


def _money(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ") + " USD"


def template_explanation(facts: dict) -> str:
    diff = facts["price"] - facts["typical"]
    rel = "вище" if diff > 0 else "нижче"
    text = (f"Прогнозована медіанна вартість житла — {_money(facts['price'])} (80 % інтервал: "
            f"{_money(facts['low'])} – {_money(facts['high'])}). Це {rel} за типовий квартал вибірки "
            f"({_money(facts['typical'])}) на {_money(abs(diff))}.")
    up = [d for d in facts["drivers"] if d["delta"] > 0]
    down = [d for d in facts["drivers"] if d["delta"] < 0]
    if up:
        text += " Підвищують ціну: " + "; ".join(f"{d['label']} (+{_money(d['delta'])})" for d in up) + "."
    if down:
        text += " Знижують ціну: " + "; ".join(f"{d['label']} ({_money(d['delta'])})" for d in down) + "."
    return text + " Прогноз статистичний і має похибку."


def _user_prompt(facts: dict) -> str:
    return (f"Факти (JSON): {json.dumps(facts, ensure_ascii=False)}\n\n"
            "Завдання: поясни, чому модель дала саме такий прогноз ціни, які чинники його підвищують "
            "і які знижують, і наскільки йому можна довіряти.")


def stream_explanation(facts: dict, client: httpx.Client | None = None, url: str | None = None,
                       model: str | None = None, timeout: float | None = None) -> Iterator[str]:
    url = (url or settings.ollama_url).rstrip("/")
    payload = {
        "model": model or settings.ollama_model,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": _user_prompt(facts)}],
        "stream": True, "think": False,
        "options": {"temperature": 0.3, "num_ctx": 2048},
    }
    own = client is None
    client = client or httpx.Client(timeout=timeout or settings.llm_timeout)
    produced = False
    try:
        with client.stream("POST", f"{url}/api/chat", json=payload) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line.strip():
                    continue
                chunk = json.loads(line).get("message", {}).get("content", "")
                if chunk:
                    produced = True
                    yield chunk
    except (httpx.HTTPError, json.JSONDecodeError):
        pass
    finally:
        if own:
            client.close()
    if not produced:
        yield template_explanation(facts)
