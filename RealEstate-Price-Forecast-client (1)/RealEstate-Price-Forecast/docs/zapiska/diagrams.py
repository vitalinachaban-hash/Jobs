"""Прості UML/архітектурні діаграми на matplotlib (без зовнішніх залежностей)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 140})
EDGE = "#334155"


def _box(ax, x, y, w, h, text, fc="#E8F0FE", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=EDGE, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal")


def _arrow(ax, p, q, text="", style="->", ls="-", fs=8):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle=style, lw=1.2, color=EDGE, ls=ls))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.12, text, ha="center", fontsize=fs, color="#475569")


def architecture(path, layers, links=()):
    """layers: список (назва_шару, [елементи], колір); малюється зверху вниз."""
    h = 1.45 * len(layers)
    fig, ax = plt.subplots(figsize=(9, 1.4 * len(layers) + 0.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, h); ax.axis("off")
    for i, (name, items, color) in enumerate(layers):
        y = h - 1.45 * (i + 1) + 0.15
        ax.add_patch(FancyBboxPatch((0.1, y), 9.8, 1.15, boxstyle="round,pad=0.02,rounding_size=0.1", fc="#F8FAFC", ec="#94A3B8", lw=1))
        ax.text(0.25, y + 1.0, name, fontsize=9, fontweight="bold", va="top", color="#0F172A")
        w = 9.4 / len(items)
        for j, it in enumerate(items):
            _box(ax, 0.3 + j * w + 0.05, y + 0.1, w - 0.2, 0.65, it, fc=color, fs=8.5)
        if i:
            _arrow(ax, (5, y + 1.3), (5, y + 1.15 + 0.15 - 0.0))
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def pipeline(path, steps, colors=None):
    n = len(steps)
    fig, ax = plt.subplots(figsize=(10, 2.3))
    ax.set_xlim(0, n * 2.0); ax.set_ylim(0, 2); ax.axis("off")
    for i, s in enumerate(steps):
        _box(ax, i * 2.0 + 0.1, 0.4, 1.55, 1.2, s, fc=(colors or ["#E8F0FE"] * n)[i], fs=8)
        if i < n - 1:
            _arrow(ax, (i * 2.0 + 1.67, 1.0), (i * 2.0 + 2.08, 1.0))
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def classes(path, specs, edges, cols=3):
    """specs: [(ім'я, [поля], [методи])]; edges: [(i, j, підпис)] — залежності між класами."""
    rows = -(-len(specs) // cols)
    fig, ax = plt.subplots(figsize=(10, 2.9 * rows))
    ax.set_xlim(0, cols * 3.4); ax.set_ylim(0, rows * 3.0); ax.axis("off")
    pos = {}
    for k, (name, fields, methods) in enumerate(specs):
        r, c = divmod(k, cols)
        x, y = c * 3.4 + 0.15, (rows - 1 - r) * 3.0 + 0.2
        w, h = 3.0, 2.55
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0", fc="#FFFFFF", ec=EDGE, lw=1.3))
        ax.add_patch(FancyBboxPatch((x, y + h - 0.5), w, 0.5, boxstyle="square,pad=0", fc="#DBEAFE", ec=EDGE, lw=1.3))
        ax.text(x + w / 2, y + h - 0.25, name, ha="center", va="center", fontsize=9.5, fontweight="bold")
        yy = y + h - 0.75
        for f in fields:
            ax.text(x + 0.08, yy, f, fontsize=7.4, va="center", family="DejaVu Sans Mono"); yy -= 0.2
        ax.plot([x, x + w], [yy + 0.1] * 2, color=EDGE, lw=1)
        yy -= 0.1
        for m in methods:
            ax.text(x + 0.08, yy, m, fontsize=7.4, va="center", family="DejaVu Sans Mono"); yy -= 0.2
        pos[k] = (x + w / 2, y + h / 2, w, h)
    for i, j, label in edges:
        (x1, y1, w1, h1), (x2, y2, w2, h2) = pos[i], pos[j]
        if abs(y1 - y2) < 0.1:
            p = (x1 + w1 / 2 * (1 if x2 > x1 else -1), y1); q = (x2 - w2 / 2 * (1 if x2 > x1 else -1), y2)
        else:
            p = (x1, y1 + h1 / 2 * (1 if y2 > y1 else -1)); q = (x2, y2 - h2 / 2 * (1 if y2 > y1 else -1))
        _arrow(ax, p, q, label, style="-|>", fs=7)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def sequence(path, actors, messages):
    """messages: (від, до, текст[, 'dashed'])."""
    n = len(actors)
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(messages) + 1.6))
    ax.set_xlim(0, n); ax.set_ylim(-len(messages) - 0.8, 1.2); ax.axis("off")
    xs = {a: i + 0.5 for i, a in enumerate(actors)}
    for a, x in xs.items():
        _box(ax, x - 0.42, 0.25, 0.84, 0.6, a, fc="#DBEAFE", fs=8, bold=True)
        ax.plot([x, x], [0.25, -len(messages) - 0.6], color="#94A3B8", lw=1, ls="--")
    for k, m in enumerate(messages):
        a, b, t = m[:3]
        y = -k - 0.4
        dashed = len(m) > 3
        if a == b:
            ax.annotate("", xy=(xs[a] + 0.02, y - 0.3), xytext=(xs[a] + 0.02, y), arrowprops=dict(arrowstyle="->", lw=1.1, color=EDGE, connectionstyle="arc3,rad=-1.2"))
            ax.text(xs[a] + 0.18, y - 0.12, t, fontsize=7.6, va="center")
        else:
            _arrow(ax, (xs[a], y), (xs[b], y), "", ls="--" if dashed else "-")
            ax.text((xs[a] + xs[b]) / 2, y + 0.1, t, ha="center", fontsize=7.6)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)
