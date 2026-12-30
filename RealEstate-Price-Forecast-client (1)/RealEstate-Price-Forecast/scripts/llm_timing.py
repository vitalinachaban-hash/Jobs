"""Замір часу й якості LLM-пояснень на реальних об'єктах тестової вибірки → models/llm_timing.json."""
import argparse
import json
import re
import time

import _path  # noqa: F401

from reprice.config import ROOT, settings
from reprice.data import RAW_FEATURES, prepare, split
from reprice.explain import local_contributions
from reprice.llm import build_facts, stream_explanation, template_explanation
from reprice.models import PriceModel


def _digits(x) -> str:
    return re.sub(r"\D", "", f"{abs(float(x)):.0f}")


def grounded(text: str, facts: dict) -> bool:
    """Усі числа з тексту мають бути у фактах (перевіряємо числа ≥ 3 цифр; формат пробілів не важливий)."""
    allowed = {_digits(facts[k]) for k in ("price", "low", "high", "typical")}
    allowed |= {_digits(d["delta"]) for d in facts["drivers"]}
    allowed |= {_digits(abs(facts["price"] - facts["typical"]))}
    allowed |= {_digits(v) for v in facts["input"].values()} | {"80"}
    clean = text.replace(" ", " ").replace(" ", " ")
    nums = {re.sub(r"\D", "", n) for n in re.findall(r"\d[\d ]*\d", clean)}
    return all(n in allowed or len(n) < 3 for n in nums)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    pm = PriceModel.load(str(ROOT / settings.model_path))
    X, y = prepare()
    _, Xte, _, _ = split(X, y)
    typical = pm.predict_one({c: pm.medians[c] for c in RAW_FEATURES})["price_usd"]
    runs = []
    for i in range(a.n):
        raw = {k: float(Xte.iloc[i * 37][k]) for k in RAW_FEATURES}
        facts = build_facts(raw, pm.predict_one(raw), local_contributions(pm, raw), typical)
        t0, first, text = time.perf_counter(), None, ""
        for ch in stream_explanation(facts):
            first = first or time.perf_counter() - t0
            text += ch
        total = time.perf_counter() - t0
        fb = text == template_explanation(facts)
        cyr = sum(c.isalpha() and "а" <= c.lower() <= "я" or c in "іїєґ" for c in text) / max(1, sum(c.isalpha() for c in text))
        runs.append({"i": i, "first_token_s": round(first or 0, 2), "total_s": round(total, 2), "fallback": fb,
                     "grounded": grounded(text, facts), "cyrillic_share": round(cyr, 3),
                     "sentences": len(re.findall(r"[.!?](\s|$)", text)), "text": text})
        print(i, runs[-1]["total_s"], fb, runs[-1]["grounded"])
    ok = [r for r in runs if not r["fallback"]]
    def mean(k): return round(sum(r[k] for r in ok) / len(ok), 2) if ok else None
    summary = {"model": settings.ollama_model, "n": len(runs), "n_llm": len(ok),
               "grounded_share": round(sum(r["grounded"] for r in ok) / len(ok), 3) if ok else None,
               "mean_first_token_s": mean("first_token_s"), "mean_total_s": mean("total_s"),
               "mean_cyrillic_share": mean("cyrillic_share"), "mean_sentences": mean("sentences"), "runs": runs}
    (ROOT / "models" / "llm_timing.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf8")
    print({k: v for k, v in summary.items() if k != "runs"})


if __name__ == "__main__":
    main()
