"""Make the report figures from runs/main/analysis/*.csv (written by analyze.py).

Run from the Project folder:
    .venv/Scripts/python -m drop-data-pruning.tools.make_figures --analysis runs/main/analysis --out report/figures

Only reads the CSVs, never the raw results, so the figures always match the tables.
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CLASSES = ["plane", "car", "bird", "cat", "deer", "dog", "frog", "horse", "ship", "truck"]

# Paper numbers, CIFAR-10 / VGG-16, appendix table "Average and worst-class accuracy (in %)
# when pruning datasets to d=0.3,0.5,0.8", arXiv 2404.05579v4 TeX source.
# worst-class: Random+DRoP minus Random.
PAPER_DWORST = {0.3: 82.1 - 75.5, 0.5: 85.9 - 80.1, 0.8: 84.9 - 82.2}

# colors (validated categorical slots 1-3 of the default palette)
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
GRAY = "#666666"
SEED_MARKERS = {0: "o", 1: "s", 2: "^"}
K_COLORS = {1: ORANGE, 3: AQUA, 5: BLUE}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# Figures are drawn at the size they are printed (report text width 5.5 in, see the
# \includegraphics widths in report/main.tex), so LaTeX does not scale them and the
# font sizes below are the printed sizes.
TEXT_W = 5.5
W_HALF = 0.49 * TEXT_W      # one panel of Figure 1 (minipage 0.49\linewidth)
W_CLASSES = 0.75 * TEXT_W   # fig_classes_d05 at 0.75\linewidth
W_RQ2 = 0.85 * TEXT_W       # fig_rq2_k at 0.85\linewidth
NOTE_SIZE = 7               # text written inside a plot


def style():
    plt.rcParams.update({
        "font.size": 8.5,
        "axes.titlesize": 8.5,
        "axes.labelsize": 8.5,
        "legend.fontsize": 7.5,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": GRAY,
        "axes.grid": True,
        "grid.color": "#dddddd",
        "grid.linewidth": 0.5,
        "pdf.fonttype": 42,
    })


PNG = False  # set by --png: also write a .png next to each .pdf (for a quick look)


def save(fig, out, name):
    fig.savefig(os.path.join(out, name + ".pdf"))
    if PNG:
        fig.savefig(os.path.join(out, name + ".png"), dpi=200)


def zero_line(ax):
    ax.axhline(0, color=GRAY, linewidth=0.8, zorder=1)


def seed_dots(ax, x, ys, seeds, color, jitter=0.0, label_seeds=False):
    # one marker shape per seed so seed pairing can be followed by eye
    for i, (y, s) in enumerate(zip(ys, seeds)):
        ax.scatter(x + jitter * (i - 1), y, marker=SEED_MARKERS[s], s=22, facecolor="white",
                   edgecolor=color, linewidth=1.2, zorder=3,
                   label=("seed %d" % s) if label_seeds else None)


def mean_bar(ax, x, ys, color, width=0.18):
    m = np.mean(ys)
    sd = np.std(ys, ddof=1) if len(ys) > 1 else 0.0
    ax.hlines(m, x - width, x + width, color=color, linewidth=2, zorder=4)
    ax.vlines(x, m - sd, m + sd, color=color, linewidth=1, zorder=4)
    return m, sd


def fig_rq1(paired, out):
    # Delta worst-class (DRoP K=5 - Random) per seed, for d = 0.3/0.5/0.8, vs the paper
    fig, ax = plt.subplots(figsize=(W_HALF, 2.1))
    zero_line(ax)
    ds = [0.3, 0.5, 0.8]
    for j, d in enumerate(ds):
        rows = [r for r in paired if float(r["d"]) == d and r["K"] == "5"]
        rows.sort(key=lambda r: int(r["seed"]))
        ys = [100 * float(r["d_worst"]) for r in rows]
        seeds = [int(r["seed"]) for r in rows]
        seed_dots(ax, j, ys, seeds, BLUE, jitter=0.08, label_seeds=(j == 0))
        m, sd = mean_bar(ax, j, ys, BLUE)
        ax.scatter(j + 0.3, PAPER_DWORST[d], marker="X", s=40, color=ORANGE, zorder=5,
                   label="paper" if j == 0 else None)
    ax.set_xticks(range(len(ds)))
    ax.set_xticklabels(["d = %.1f" % d for d in ds])
    ax.set_xlim(-0.5, len(ds) - 0.3)
    ax.set_ylabel("worst-class gain (points)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False,
              handletextpad=0.2, columnspacing=0.8)
    fig.tight_layout()
    save(fig, out, "fig_rq1_gain")
    plt.close(fig)


def fig_classes(paired, runs, out, d=0.5, K="5"):
    # left: images kept per class (DRoP K=5 minus Random); right: recall change per class
    p_rows = [r for r in paired if float(r["d"]) == d and r["K"] == K]
    r_drop = {int(r["seed"]): r for r in runs if float(r["d"]) == d and r["method"] == "DRoP" and r["K"] == K}
    r_rand = {int(r["seed"]): r for r in runs if float(r["d"]) == d and r["method"] == "Random"}
    seeds = sorted(set(r_drop) & set(r_rand))
    y = np.arange(len(CLASSES))[::-1]

    fig, axes = plt.subplots(1, 2, figsize=(W_CLASSES, 1.85), sharey=True)
    for ax in axes:
        ax.axvline(0, color=GRAY, linewidth=0.8, zorder=1)
        ax.grid(axis="y", visible=False)

    kept = np.array([[int(r_drop[s]["kept_" + c]) - int(r_rand[s]["kept_" + c]) for c in CLASSES] for s in seeds])
    rec = np.array([[100 * float(r["d_recall_" + c]) for c in CLASSES]
                    for r in sorted(p_rows, key=lambda r: int(r["seed"]))])
    p_seeds = sorted(int(r["seed"]) for r in p_rows)

    for ax, vals, ss, xlabel in [(axes[0], kept, seeds, "extra images kept vs Random"),
                                 (axes[1], rec, p_seeds, "recall change (points)")]:
        m = vals.mean(axis=0)
        ax.barh(y, m, height=0.6, color=BLUE, alpha=0.35, zorder=2)
        for i, s in enumerate(ss):
            ax.scatter(vals[i], y, marker=SEED_MARKERS[s], s=14, facecolor="white", edgecolor=BLUE,
                       linewidth=1, zorder=3, label="seed %d" % s)
        ax.set_xlabel(xlabel)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(CLASSES)
    axes[0].legend(loc="lower right", frameon=False)   # empty corner: ship/truck rows, right of 0
    fig.tight_layout()
    save(fig, out, "fig_classes_d05")
    plt.close(fig)


def fig_rq2(paired, quotas, out, d=0.5, quota_seed=1):
    # left: worst-class gain per seed for K = 1/3/5; right: one seed's quota vector for K = 1/3/5
    fig, axes = plt.subplots(1, 2, figsize=(W_RQ2, 2.1), gridspec_kw={"width_ratios": [1, 2]})
    ax = axes[0]
    zero_line(ax)
    Ks = [1, 3, 5]
    for j, K in enumerate(Ks):
        rows = sorted([r for r in paired if float(r["d"]) == d and r["K"] == str(K)], key=lambda r: int(r["seed"]))
        ys = [100 * float(r["d_worst"]) for r in rows]
        seed_dots(ax, j, ys, [int(r["seed"]) for r in rows], K_COLORS[K], jitter=0.08, label_seeds=False)
        mean_bar(ax, j, ys, K_COLORS[K])
    ax.scatter(2.35, PAPER_DWORST[d], marker="X", s=40, color=GRAY, zorder=5, label="paper")
    ax.set_xticks(range(len(Ks)))
    ax.set_xticklabels(["K=%d" % K for K in Ks])
    ax.set_xlim(-0.5, 2.6)
    ax.set_ylabel("worst-class gain (points)")
    ax.legend(loc="lower right", frameon=False)
    ax.set_title("(a) gain over Random, d = %.1f" % d)

    ax = axes[1]
    ax.grid(axis="x", visible=False)
    x = np.arange(len(CLASSES))
    w = 0.26
    for i, K in enumerate(Ks):
        row = [r for r in quotas if float(r["d"]) == d and int(r["seed"]) == quota_seed and r["K"] == str(K)][0]
        ax.bar(x + (i - 1) * w, [int(row["kept_" + c]) for c in CLASSES], width=w - 0.03,
               color=K_COLORS[K], label="K=%d" % K, zorder=2)
    ax.axhline(5000 * d, color=GRAY, linestyle="--", linewidth=0.8, zorder=1)
    ax.text(len(CLASSES) - 0.5, 5000 * d + 80, "Random", ha="right", va="bottom", fontsize=NOTE_SIZE, color=GRAY)
    ax.set_xticks(x)
    ax.set_xticklabels(CLASSES, rotation=35, ha="right", rotation_mode="anchor")
    ax.set_ylabel("images kept")
    ax.set_title("(b) DRoP quota, seed %d" % quota_seed)
    ax.set_ylim(0, 6000)
    ax.legend(loc="upper left", ncol=3, frameon=False)
    fig.tight_layout()
    save(fig, out, "fig_rq2_k")
    plt.close(fig)


def fig_cost(runs, cost, out, d=0.5):
    # worst-class accuracy per seed against training work (full-data epochs, query
    # models included) for Random, DRoP K=1/3/5 at d and Full. Mean minutes as text.
    configs = [("Random", "", GRAY, "Random"), ("DRoP", "1", K_COLORS[1], "K=1"),
               ("DRoP", "3", K_COLORS[3], "K=3"), ("DRoP", "5", K_COLORS[5], "K=5"),
               ("Full", "", "#222222", "Full")]
    # where each label goes (K=3 and Full sit close together): above / below the
    # points, or to the right of the mean
    label_side = {"Random": "below", "K=1": "below", "K=3": "right", "Full": "above", "K=5": "below"}
    fig, ax = plt.subplots(figsize=(W_HALF, 2.1))
    for method, K, color, name in configs:
        dd = 1.0 if method == "Full" else d
        c = [r for r in cost if float(r["d"]) == dd and r["method"] == method and r["K"] == K]
        rs = sorted([r for r in runs if float(r["d"]) == dd and r["method"] == method and r["K"] == K],
                    key=lambda r: int(r["seed"]))
        if len(c) != 1 or not rs:
            raise SystemExit("fig_cost: no data for %s %s at d=%s" % (method, K, dd))
        x = float(c[0]["total_work"])
        ys = [100 * float(r["worst"]) for r in rs]
        for i, (y, r) in enumerate(zip(ys, rs)):
            s = int(r["seed"])
            ax.scatter(x + 2.0 * (i - 1), y, marker=SEED_MARKERS[s], s=22, facecolor="white",
                       edgecolor=color, linewidth=1.2, zorder=3)
        m, sd = mean_bar(ax, x, ys, color, width=5)
        # mean of the per-run times, rounded once here (cost.csv's minutes_mean is already
        # rounded to 0.1, and rounding it again gave 126 instead of 125 for K=3)
        minutes = np.mean([float(r["time_total_min"]) for r in rs])
        label = "%s\n%.0f min" % (name, minutes)
        side = label_side[name]
        if side == "right":
            pos, ha, va = (x + 7, m), "left", "center"
        elif side == "above":
            pos, ha, va = (x, max(max(ys), m + sd) + 1.0), "center", "bottom"
        else:
            pos, ha, va = (x, min(min(ys), m - sd) - 1.0), "center", "top"
        ax.text(pos[0], pos[1], label, ha=ha, va=va, fontsize=NOTE_SIZE, color="#333333", linespacing=0.95,
                zorder=6, bbox=dict(facecolor="white", edgecolor="none", pad=0.3))
    ax.axvline(160, color=GRAY, linestyle="--", linewidth=0.8, zorder=1)
    for s in sorted(SEED_MARKERS):
        ax.scatter([], [], marker=SEED_MARKERS[s], s=22, facecolor="white", edgecolor=GRAY,
                   linewidth=1.2, label="seed %d" % s)
    ax.set_xlabel("training work (full-data epochs)")
    ax.set_ylabel("worst-class accuracy (%)")
    ax.set_xlim(105, 215)
    lo = min(100 * float(r["worst"]) for r in runs if float(r["d"]) in (d, 1.0))
    hi = max(100 * float(r["worst"]) for r in runs if float(r["d"]) in (d, 1.0))
    ax.set_ylim(lo - 7, hi + 4.5)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False,
              handletextpad=0.2, columnspacing=0.8)
    fig.tight_layout()
    save(fig, out, "fig_cost")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--analysis", default="runs/main/analysis")
    p.add_argument("--out", default="report/figures")
    p.add_argument("--png", action="store_true")
    a = p.parse_args()
    global PNG
    PNG = a.png
    os.makedirs(a.out, exist_ok=True)
    paired = read_csv(os.path.join(a.analysis, "paired.csv"))
    runs = read_csv(os.path.join(a.analysis, "runs.csv"))
    quotas = read_csv(os.path.join(a.analysis, "quotas.csv"))
    cost = read_csv(os.path.join(a.analysis, "cost.csv"))
    style()
    fig_rq1(paired, a.out)
    fig_classes(paired, runs, a.out)
    fig_rq2(paired, quotas, a.out)
    fig_cost(runs, cost, a.out)
    print("wrote 4 figures to", a.out)


if __name__ == "__main__":
    main()
