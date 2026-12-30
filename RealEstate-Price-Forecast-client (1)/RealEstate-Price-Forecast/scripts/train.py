"""Порівняння моделей, абляції, інтервал, важливість ознак → models/*.json, *.png, price_model.joblib."""
import json
import time

import _path  # noqa: F401
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.base import clone
from sklearn.model_selection import KFold, cross_val_score, learning_curve

from reprice.config import ROOT, settings
from reprice.data import MODEL_FEATURES, RAW_FEATURES, USD, load_raw, prepare, split
from reprice.explain import global_importance
from reprice.models import MAIN, candidates, fit_price_model, metrics

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 130})
FIG = ROOT / "docs" / "zapiska" / "fig"
MOD = ROOT / "models"
FIG.mkdir(parents=True, exist_ok=True)


def main():
    seed = settings.seed
    raw = load_raw()
    X, y = prepare()
    Xtr, Xte, ytr, yte = split(X, y)
    out = {"n_raw": len(raw), "n_clean": len(X), "n_train": len(Xtr), "n_test": len(Xte),
           "n_features": len(MODEL_FEATURES), "censored_share": float((raw["MedHouseVal"] >= 5.0).mean()),
           "target_mean_usd": float(y.mean() * USD), "target_median_usd": float(y.median() * USD),
           "target_std_usd": float(y.std() * USD)}

    # 1. порівняння моделей
    res = {}
    for name, m in candidates(seed).items():
        t0 = time.perf_counter()
        m.fit(Xtr, ytr)
        fit_s = time.perf_counter() - t0
        pred = m.predict(Xte)
        cv = cross_val_score(clone(m), Xtr, ytr, cv=KFold(5, shuffle=True, random_state=seed),
                             scoring="neg_mean_absolute_error", n_jobs=1)
        res[name] = {**metrics(yte, pred), "fit_s": fit_s, "cv_mae_usd": float(-cv.mean() * USD),
                     "cv_mae_std": float(cv.std() * USD)}
        print(name, {k: round(v, 3) for k, v in res[name].items()})
    out["models"] = res

    # 2. абляція груп ознак (основна модель)
    base_cols = list(RAW_FEATURES)
    sets = {"Лише вхідні 8 ознак": base_cols,
            "+ співвідношення (кімнати)": base_cols + ["BedroomRatio", "RoomsPerPerson"],
            "+ географічні відстані": base_cols + ["DistLA", "DistSF", "DistCoast"],
            "Усі 13 ознак": MODEL_FEATURES}
    abl = {}
    for label, cols in sets.items():
        m = candidates(seed)[MAIN].fit(Xtr[cols], ytr)
        abl[label] = metrics(yte, m.predict(Xte[cols]))
    out["ablation"] = abl

    # 3. фінальна модель + інтервал
    pm = fit_price_model(Xtr, ytr, seed)
    pred = pm.predict_frame(Xte)
    lo, hi = pm.lo.predict(Xte), pm.hi.predict(Xte)
    lo, hi = np.minimum(lo, pred), np.maximum(hi, pred)
    out["final"] = metrics(yte, pred)
    out["interval"] = {"coverage": float(np.mean((yte.values >= lo) & (yte.values <= hi))),
                       "mean_width_usd": float(np.mean(hi - lo) * USD), "nominal": 0.8}
    rng = np.random.default_rng(seed)
    idx = [rng.integers(0, len(yte), len(yte)) for _ in range(500)]
    boots = [metrics(yte.values[i], pred[i]) for i in idx]
    out["final_ci95"] = {k: [float(np.quantile([b[k] for b in boots], 0.025)), float(np.quantile([b[k] for b in boots], 0.975))]
                         for k in ("mae_usd", "rmse_usd", "r2")}
    cens = yte.values >= 5.0
    out["final_uncensored"] = metrics(yte.values[~cens], pred[~cens])
    err = (pred - yte.values) * USD
    out["error_quantiles_usd"] = {str(q): float(np.quantile(np.abs(err), q)) for q in (0.5, 0.8, 0.9, 0.95)}
    pm.save(str(ROOT / settings.model_path))

    # 4. важливість ознак
    out["importance"] = global_importance(pm.point, Xte[MODEL_FEATURES], yte, seed=seed)

    # 5. похибка по ціновим сегментам
    bins = [0, 1.5, 2.5, 3.5, 6]
    seg = []
    for a, b in zip(bins[:-1], bins[1:]):
        mk = (yte.values >= a) & (yte.values < b)
        seg.append({"range_usd": f"{int(a * USD // 1000)}–{int(b * USD // 1000)} тис.", "n": int(mk.sum()),
                    "mae_usd": float(np.mean(np.abs(err[mk]))), "bias_usd": float(np.mean(-err[mk]))})
    out["segments"] = seg

    # 6. крива навчання
    sizes, tr_sc, va_sc = learning_curve(candidates(seed)[MAIN], Xtr, ytr, train_sizes=np.linspace(0.1, 1, 6),
                                         cv=KFold(4, shuffle=True, random_state=seed),
                                         scoring="neg_mean_absolute_error", n_jobs=1)
    out["learning_curve"] = {"sizes": sizes.tolist(), "train_mae": (-tr_sc.mean(1) * USD).tolist(),
                             "val_mae": (-va_sc.mean(1) * USD).tolist()}
    with open(MOD / "metrics.json", "w", encoding="utf8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # ---- графіки
    names = list(res)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    ax[0].barh(names, [res[n]["mae_usd"] / 1000 for n in names], color="#4C78A8")
    ax[0].set_xlabel("MAE, тис. USD (менше — краще)")
    ax[1].barh(names, [res[n]["r2"] for n in names], color="#59A14F")
    ax[1].set_xlabel("R² (більше — краще)")
    ax[1].set_yticklabels([])
    for a in ax:
        a.invert_yaxis()
    fig.tight_layout()
    fig.savefig(FIG / "models_compare.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.2, 5))
    ax.scatter(yte * USD / 1000, pred * USD / 1000, s=4, alpha=.35, color="#4C78A8")
    mx = 520
    ax.plot([0, mx], [0, mx], "r--", lw=1)
    ax.set_xlim(0, mx); ax.set_ylim(0, mx)
    ax.set_xlabel("Фактична ціна, тис. USD"); ax.set_ylabel("Прогноз, тис. USD")
    fig.tight_layout(); fig.savefig(FIG / "pred_vs_true.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.hist(err / 1000, bins=60, color="#F28E2B")
    ax.axvline(0, color="k", lw=1)
    ax.set_xlabel("Похибка прогнозу (прогноз − факт), тис. USD"); ax.set_ylabel("Кількість")
    fig.tight_layout(); fig.savefig(FIG / "residuals.png"); plt.close(fig)

    imp = out["importance"][:10][::-1]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.barh([i["feature"] for i in imp], [i["mae_increase_usd"] / 1000 for i in imp],
            xerr=[i["std"] / 1000 for i in imp], color="#B07AA1")
    ax.set_xlabel("Зростання MAE при перемішуванні ознаки, тис. USD")
    fig.tight_layout(); fig.savefig(FIG / "importance.png"); plt.close(fig)

    lc = out["learning_curve"]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot(lc["sizes"], np.array(lc["train_mae"]) / 1000, "o-", label="навчання")
    ax.plot(lc["sizes"], np.array(lc["val_mae"]) / 1000, "s-", label="валідація")
    ax.set_xlabel("Розмір навчальної вибірки"); ax.set_ylabel("MAE, тис. USD"); ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "learning_curve.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.hist(y * USD / 1000, bins=60, color="#76B7B2")
    ax.set_xlabel("Медіанна вартість житла, тис. USD"); ax.set_ylabel("Кількість кварталів")
    fig.tight_layout(); fig.savefig(FIG / "target_hist.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.6, 5))
    sc = ax.scatter(raw["Longitude"], raw["Latitude"], c=raw["MedHouseVal"] * USD / 1000, s=2, cmap="viridis")
    fig.colorbar(sc, label="тис. USD")
    ax.set_xlabel("Довгота"); ax.set_ylabel("Широта")
    fig.tight_layout(); fig.savefig(FIG / "geo_map.png"); plt.close(fig)

    corr = X.assign(**{"Ціна": y}).corr()
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr))); ax.set_xticklabels(corr.columns, rotation=60, ha="right", fontsize=7)
    ax.set_yticks(range(len(corr))); ax.set_yticklabels(corr.columns, fontsize=7)
    fig.colorbar(im); fig.tight_layout(); fig.savefig(FIG / "corr.png"); plt.close(fig)
    print("OK", {k: out[k] for k in ("final", "interval")})


if __name__ == "__main__":
    main()
