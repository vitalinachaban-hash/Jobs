"""Збирання пояснювальної записки: python docs/zapiska/build_zapiska.py"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import common  # noqa: E402
import diagrams  # noqa: E402
import part1, part2, part3  # noqa: E402
from common import Refs, fmt, num, pct  # noqa: E402
from docx_helpers import Doc  # noqa: E402

FIG = HERE / "fig"
SHOTS = ROOT / "docs" / "screenshots"
TITLE = "Інтелектуальна система прогнозування вартості нерухомості з поясненням результату (ML + LLM)"
TITLE_EN = "Intelligent real-estate price forecasting system with an LLM-based explanation of the result"

REFS = Refs({
    "pace": "Pace R. K., Barry R. Sparse spatial autoregressions // Statistics & Probability Letters. – 1997. – Vol. 33, No. 3. – P. 291–297.",
    "rosen": "Rosen S. Hedonic prices and implicit markets: product differentiation in pure competition // Journal of Political Economy. – 1974. – Vol. 82, No. 1. – P. 34–55.",
    "harrison": "Harrison D., Rubinfeld D. L. Hedonic housing prices and the demand for clean air // Journal of Environmental Economics and Management. – 1978. – Vol. 5, No. 1. – P. 81–102.",
    "mullainathan": "Mullainathan S., Spiess J. Machine learning: an applied econometric approach // Journal of Economic Perspectives. – 2017. – Vol. 31, No. 2. – P. 87–106.",
    "breiman": "Breiman L. Random forests // Machine Learning. – 2001. – Vol. 45, No. 1. – P. 5–32.",
    "friedman": "Friedman J. H. Greedy function approximation: a gradient boosting machine // Annals of Statistics. – 2001. – Vol. 29, No. 5. – P. 1189–1232.",
    "ke": "Ke G. et al. LightGBM: a highly efficient gradient boosting decision tree // Advances in Neural Information Processing Systems 30 (NIPS 2017). – 2017. – P. 3146–3154.",
    "hoerl": "Hoerl A. E., Kennard R. W. Ridge regression: biased estimation for nonorthogonal problems // Technometrics. – 1970. – Vol. 12, No. 1. – P. 55–67.",
    "koenker": "Koenker R., Bassett G. Regression quantiles // Econometrica. – 1978. – Vol. 46, No. 1. – P. 33–50.",
    "pedregosa": "Pedregosa F. et al. Scikit-learn: machine learning in Python // Journal of Machine Learning Research. – 2011. – Vol. 12. – P. 2825–2830.",
    "molnar": "Molnar C. Interpretable Machine Learning: A Guide for Making Black Box Models Explainable. – 2nd ed. – 2022. – URL: https://christophm.github.io/interpretable-ml-book/",
    "fisher": "Fisher A., Rudin C., Dominici F. All models are wrong, but many are useful: learning a variable's importance by studying an entire class of prediction models simultaneously // Journal of Machine Learning Research. – 2019. – Vol. 20, No. 177. – P. 1–81.",
    "ribeiro": "Ribeiro M. T., Singh S., Guestrin C. “Why should I trust you?”: explaining the predictions of any classifier // Proc. 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. – 2016. – P. 1135–1144.",
    "lundberg": "Lundberg S. M., Lee S.-I. A unified approach to interpreting model predictions // Advances in Neural Information Processing Systems 30 (NIPS 2017). – 2017. – P. 4765–4774.",
    "doshi": "Doshi-Velez F., Kim B. Towards a rigorous science of interpretable machine learning // arXiv:1702.08608. – 2017.",
    "qwen": "Yang A. et al. Qwen3 technical report // arXiv:2505.09388. – 2025.",
    "ollama": "Ollama: документація. – URL: https://ollama.com (дата звернення: 2026).",
    "fastapi": "FastAPI: документація. – URL: https://fastapi.tiangolo.com (дата звернення: 2026).",
    "hastie": "Hastie T., Tibshirani R., Friedman J. The Elements of Statistical Learning: Data Mining, Inference, and Prediction. – 2nd ed. – New York: Springer, 2009. – 745 p.",
})

ABBR = ["API – Application Programming Interface, програмний інтерфейс застосунку",
        "AVM – Automated Valuation Model, модель автоматизованої оцінки вартості",
        "CSS – Cascading Style Sheets, каскадні таблиці стилів",
        "CV – Cross-Validation, перехресна валідація",
        "GPU – Graphics Processing Unit, графічний процесор",
        "HTML – HyperText Markup Language, мова гіпертекстової розмітки",
        "HTTP – HyperText Transfer Protocol, протокол передачі гіпертексту",
        "JSON – JavaScript Object Notation, текстовий формат обміну даними",
        "LLM – Large Language Model, велика мовна модель",
        "MAE – Mean Absolute Error, середня абсолютна похибка",
        "MAPE – Mean Absolute Percentage Error, середня абсолютна відсоткова похибка",
        "ML – Machine Learning, машинне навчання",
        "REST – Representational State Transfer, архітектурний стиль веб-сервісів",
        "RMSE – Root Mean Squared Error, корінь із середньоквадратичної похибки",
        "SSE – Server-Sent Events, потокова передача подій від сервера",
        "UML – Unified Modeling Language, уніфікована мова моделювання",
        "XAI – Explainable Artificial Intelligence, пояснюваний штучний інтелект",
        "R² – коефіцієнт детермінації",
        "ШІ – штучний інтелект"]


def load(path):
    p = ROOT / path
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else None


def count_loc():
    n = 0
    for folder, exts in (("reprice", (".py",)), ("web", (".js", ".html", ".css")), ("scripts", (".py",))):
        for p in (ROOT / folder).rglob("*"):
            if p.suffix in exts:
                n += sum(1 for line in p.read_text(encoding="utf8").splitlines() if line.strip())
    return n


def count_tests():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf8").stdout
    desc = {"test_pipeline.py": "дані, ознаки, метрики, перевага над базовим рівнем, інтервал, внески груп, шаблон пояснення",
            "test_api.py": "ендпоінти, валідація (код 422), SSE-пояснення з резервним шаблоном"}
    rows, total = [["Модуль тестів", "Тестів", "Що перевіряється"]], 0
    for f in sorted((ROOT / "tests").glob("test_*.py")):
        n = sum(1 for line in out.splitlines() if line.startswith(f"tests/{f.name}::"))
        total += n
        rows.append([f.name, str(n), desc.get(f.name, "")])
    rows.append(["Усього", str(total), ""])
    return rows, total


def make_diagrams():
    FIG.mkdir(exist_ok=True)
    diagrams.architecture(FIG / "architecture.png", [
        ("Клієнт (браузер)", ["Форма прогнозу", "Діаграма внесків", "Потоковий текст пояснення", "Сторінка аналітики"], "#DBEAFE"),
        ("REST API (FastAPI, Uvicorn)", ["/api/meta", "/api/predict", "/api/explain (SSE)", "/api/analytics"], "#DCFCE7"),
        ("Шар ML та пояснень (reprice)", ["data: очищення, ознаки", "models: PriceModel", "explain: внески груп", "llm: факти, промпт"], "#FEF9C3"),
        ("Зовнішні компоненти та артефакти", ["models/price_model.joblib", "models/metrics.json", "Ollama + Qwen3-4B", "data/california_housing.csv"], "#FCE7F3"),
    ])
    diagrams.pipeline(FIG / "pipeline.png", ["Ввід 8 ознак", "Валідація (Pydantic)", "Похідні ознаки (13)", "Прогноз + інтервал", "Внески груп чинників", "Факти (JSON)", "Пояснення LLM (SSE)"],
                      ["#DBEAFE", "#DCFCE7", "#FEF9C3", "#FEF9C3", "#FEF9C3", "#FCE7F3", "#FCE7F3"])
    diagrams.classes(FIG / "classes.png", [
        ("Data (data.py)", ["RAW_FEATURES (8)", "MODEL_FEATURES (13)"], ["load_raw() / clean()", "add_features(df)", "prepare() / split()"]),
        ("PriceModel", ["point: HistGBR", "lo, hi: HistGBR (q=0,1/0,9)", "medians: dict"], ["predict_frame(X)", "predict_one(raw)", "save() / load()"]),
        ("Explain (explain.py)", ["GROUPS (5 груп)"], ["global_importance()", "local_contributions()"]),
        ("Train (train.py)", ["candidates()"], ["metrics.json", "price_model.joblib", "графіки"]),
        ("API (api.py)", ["House (Pydantic)"], ["GET /api/meta", "POST /api/predict", "POST /api/explain"]),
        ("LLM (llm.py)", ["SYSTEM_PROMPT"], ["build_facts()", "template_explanation()", "stream_explanation()"]),
    ], [(3, 0, "читає"), (4, 1, "predict_one"), (5, 2, "факти"), (0, 1, "ознаки"), (2, 1, "модель"), (4, 5, "викликає")], cols=3)
    diagrams.sequence(FIG / "sequence.png", ["Браузер", "FastAPI", "PriceModel", "Explain", "Ollama"], [
        ("Браузер", "FastAPI", "POST /api/predict (8 ознак)"),
        ("FastAPI", "FastAPI", "валідація, похідні ознаки"),
        ("FastAPI", "PriceModel", "predict_one(raw)"),
        ("PriceModel", "FastAPI", "ціна, межі інтервалу", "d"),
        ("FastAPI", "Explain", "local_contributions(raw)"),
        ("Explain", "FastAPI", "внески груп", "d"),
        ("FastAPI", "Браузер", "JSON: прогноз, внески", "d"),
        ("Браузер", "FastAPI", "POST /api/explain"),
        ("FastAPI", "Ollama", "chat(факти, промпт, stream)"),
        ("Ollama", "Браузер", "потік SSE: фрагменти тексту", "d"),
    ])


def make_result_figs(M):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from reprice.config import settings
    from reprice.data import MODEL_FEATURES, USD, prepare, split
    from reprice.models import PriceModel
    seg = M["segments"]
    fig, ax = plt.subplots(figsize=(7, 3.8))
    x = np.arange(len(seg))
    ax.bar(x - 0.18, [v["mae_usd"] / 1000 for v in seg], 0.36, label="MAE", color="#4C78A8")
    ax.bar(x + 0.18, [v["bias_usd"] / 1000 for v in seg], 0.36, label="зміщення (факт − прогноз)", color="#F28E2B")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([v["range_usd"] for v in seg], fontsize=8)
    ax.set_ylabel("тис. USD"); ax.set_xlabel("Діапазон фактичної ціни"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "segments.png", dpi=130); plt.close(fig)
    ab = M["ablation"]
    fig, ax = plt.subplots(figsize=(7, 3))
    names = list(ab)
    ax.barh(names, [ab[n]["mae_usd"] / 1000 for n in names], color="#59A14F")
    ax.set_xlim(26, 31); ax.invert_yaxis(); ax.set_xlabel("MAE, тис. USD (менше — краще)")
    fig.tight_layout(); fig.savefig(FIG / "ablation.png", dpi=130); plt.close(fig)
    X, y = prepare()
    _, Xte, _, yte = split(X, y)
    pm = PriceModel.load(str(ROOT / settings.model_path))
    idx = np.random.default_rng(3).choice(len(Xte), 120, replace=False)
    Xs, ys = Xte.iloc[idx], yte.iloc[idx].values * USD / 1000
    pr = pm.point.predict(Xs[MODEL_FEATURES]) * USD / 1000
    lo = np.minimum(pm.lo.predict(Xs[MODEL_FEATURES]) * USD / 1000, pr)
    hi = np.maximum(pm.hi.predict(Xs[MODEL_FEATURES]) * USD / 1000, pr)
    o = np.argsort(pr)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.fill_between(range(len(o)), lo[o], hi[o], color="#A5B4FC", alpha=0.6, label="80 % інтервал")
    ax.plot(pr[o], color="#1D4ED8", lw=1.5, label="прогноз")
    ax.scatter(range(len(o)), ys[o], s=10, color="#DC2626", zorder=3, label="факт")
    ax.set_xlabel("120 випадкових тестових блоків (за зростанням прогнозу)"); ax.set_ylabel("тис. USD"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "interval.png", dpi=130); plt.close(fig)


def main():
    make_diagrams()
    M = load("models/metrics.json")
    make_result_figs(M)
    T = load("models/llm_timing.json")
    tests_table, n_tests = count_tests()
    # приклад фактів — для реального об'єкта
    from reprice.data import RAW_FEATURES
    from reprice.explain import local_contributions
    from reprice.llm import build_facts
    from reprice.models import PriceModel
    pm = PriceModel.load(str(ROOT / "models" / "price_model.joblib"))
    raw = {"MedInc": 8.2, "HouseAge": 15, "AveRooms": 6.8, "AveBedrms": 1.0, "Population": 900,
           "AveOccup": 2.6, "Latitude": 37.8, "Longitude": -122.4}
    typical = pm.predict_one({c: pm.medians[c] for c in RAW_FEATURES})["price_usd"]
    facts = build_facts(raw, pm.predict_one(raw), local_contributions(pm, raw), typical)
    D = {"fig": FIG, "shots": SHOTS, "m": M, "llm": T, "n_tests": n_tests, "tests_table": tests_table,
         "loc": count_loc(), "n_raw": M["n_raw"], "n_clean": M["n_clean"], "n_train": M["n_train"],
         "n_test": M["n_test"], "censored_share": M["censored_share"], "target_mean_usd": M["target_mean_usd"],
         "target_median_usd": M["target_median_usd"], "target_std_usd": M["target_std_usd"],
         "r2": M["final"]["r2"], "facts_example": json.dumps(facts, ensure_ascii=False, indent=1)}
    if T:
        runs = [r for r in T["runs"] if not r["fallback"]]
        D["llm_example"] = max(runs, key=lambda r: abs(len(r["text"]) - 600))["text"].replace(" ", " ").strip() if runs else ""
    gb = M["models"]["HistGradientBoosting"]
    figs = len(list(FIG.glob("*.png"))) + len(list(SHOTS.glob("*.png")))
    pages_hint = f"рисунків — {figs}, таблиць — 11, джерел — {len(REFS.items)}, додаток — 1"

    doc = Doc()
    common.title_page(doc, TITLE)
    common.abstracts(
        doc, TITLE, TITLE_EN, pages_hint,
        [f"Робота присвячена розробці інтелектуальної веб-системи, яка прогнозує вартість нерухомості за відкритими даними, оцінює невизначеність прогнозу та пояснює результат природною мовою.",
         f"Для експериментів використано набір California Housing ({fmt(M['n_raw'])} блоків перепису, 8 ознак), доповнений п'ятьма похідними ознаками. Порівняно базовий рівень, лінійну регресію, випадковий ліс і градієнтний бустинг. Найкращий результат дає градієнтний бустинг: MAE = {fmt(gb['mae_usd'])} USD, R² = {num(gb['r2'], 3)} на {fmt(M['n_test'])} тестових блоках. Побудовано 80-відсотковий інтервал прогнозу методом квантильної регресії (фактичне покриття {pct(M['interval']['coverage'])}).",
         "Пояснення результату має три рівні: глобальна важливість ознак (permutation importance), локальний внесок груп чинників для конкретного об'єкта та текст українською мовою, який генерує локальна велика мовна модель Qwen3-4B через Ollama. Модель отримує лише обчислені факти, що мінімізує галюцинації; якість перевіряється автоматично. За недоступності LLM використовується шаблонне пояснення.",
         "Бекенд реалізовано на Python (FastAPI, scikit-learn, pandas), клієнт — на HTML/CSS/JavaScript. Розроблено автоматичні тести, проведено абляційні експерименти, аналіз похибки за ціновими сегментами та вимірювання швидкодії LLM."],
        ["The project develops an intelligent web system that forecasts real-estate prices from open data, estimates forecast uncertainty and explains the result in natural language.",
         f"The experiments use the California Housing dataset ({fmt(M['n_raw'])} census blocks, 8 features) extended with five derived features. A baseline, ridge regression, random forest and gradient boosting are compared; gradient boosting performs best (MAE = {fmt(gb['mae_usd'])} USD, R² = {num(gb['r2'], 3)} on {fmt(M['n_test'])} test blocks). An 80% prediction interval is built with quantile regression (empirical coverage {pct(M['interval']['coverage'])}).",
         "The explanation has three levels: global permutation importance, local contributions of feature groups for a particular object, and a Ukrainian-language text generated by a local Qwen3-4B model served by Ollama. The model receives only computed facts, which limits hallucinations; groundedness is checked automatically. A template explanation is used if the LLM is unavailable.",
         "The backend is written in Python (FastAPI, scikit-learn, pandas) and the client in HTML/CSS/JavaScript. Automated tests, ablation studies, error analysis by price segment and LLM latency measurements are provided."],
        "штучний інтелект, прогнозування цін, нерухомість, регресія, градієнтний бустинг, інтервальний прогноз, пояснюваний ШІ, велика мовна модель, FastAPI",
        "artificial intelligence, price forecasting, real estate, regression, gradient boosting, prediction interval, explainable AI, large language model, FastAPI")
    common.toc_and_abbr(doc, ABBR)
    part1.intro(doc, D, REFS)
    part1.chapter1(doc, D, REFS)
    part2.chapter2(doc, D, REFS)
    part3.chapter3(doc, D, REFS)
    part3.conclusions(doc, D, REFS)
    common.references(doc, REFS)
    common.appendix(doc, ROOT, ["reprice/data.py", "reprice/models.py", "reprice/explain.py", "reprice/llm.py",
                                "reprice/api.py", "scripts/train.py"])
    out = HERE / "ZAPISKA.docx"
    doc.save(out)
    words = sum(len(p.text.split()) for p in doc.d.paragraphs)
    print("Збережено:", out, "| слів:", words, "| рисунків:", doc.fig_no, "| таблиць:", doc.tab_no)


if __name__ == "__main__":
    main()
