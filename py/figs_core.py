"""T-0053 figures -> results/core/fig_*.png
fig_hard.png : Kissat time vs formula size and vs CaDiCaL core size (two panels, shared y)
fig_map.png  : one instance, level-k core placements: Kissat, CaDiCaL and 2 shuffled Kissat runs
fig_count.png: CaDiCaL core size vs number of hole-free 1-, 2-, 3-coronas (Ganak)"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "results/core")
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": ["Noto Sans CJK JP", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6})


def load(p):
    return [json.loads(l) for l in open(os.path.join(D, p))]


def hard():
    rows = json.load(open(os.path.join(D, "eval.json")))["rows"]
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.4), sharey=True)
    for a, key, lab in ((ax[0], "clauses", "式の節数"), (ax[1], "cad_core", "CaDiCaL のコアの節数（別のソルバ）")):
        for grp, col, name in (((9, 10), BLUE, "n = 9, 10"), ((13, 14), ORANGE, "n = 13, 14")):
            r = [x for x in rows if x["n"] in grp]
            a.scatter([x[key] for x in r], [x["kis_sec"] for x in r], s=22, color=col, edgecolor="white", lw=0.8,
                      label=name, zorder=3)
        a.set_xscale("log"); a.set_yscale("log"); a.set_xlabel(lab)
    ax[0].set_ylabel("Kissat の解く時間（秒）")
    ax[0].set_title("式の大きさ: 順位相関 0.26", fontsize=10, color=INK, loc="left")
    ax[1].set_title("コアの大きさ: 順位相関 0.88", fontsize=10, color=INK, loc="left")
    ax[1].legend(frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(os.path.join(D, "fig_hard.png"), dpi=200); plt.close(fig)


def cmap():
    s = "0,1;0,2;0,3;1,2;2,1;3,0;3,1;3,2;4,0"
    core = [r for r in load("core.jsonl") if r["s"] == s]
    sh = [r for r in load("core_shuf.jsonl") if r["s"] == s][:2]
    runs = [(next(r for r in core if r["solver"] == "kissat"), "Kissat"),
            (next(r for r in core if r["solver"] == "cadical"), "CaDiCaL")] + \
           [(r, f"Kissat・式を並べ替え {r['shuffle']}") for r in sh]
    fig, ax = plt.subplots(1, len(runs), figsize=(2.6 * len(runs), 2.9))
    for a, (r, name) in zip(ax, runs):
        L = r["levels"][str(r["k"])]
        xs, ys = zip(*L["pts"])
        a.scatter(xs, ys, s=3, color=BLUE, alpha=0.35, lw=0)
        ang = [math.atan2(y, x) for x, y in L["pts"]]
        c, si = sum(map(math.cos, ang)), sum(map(math.sin, ang))
        R = math.hypot(c, si) / len(ang); th = math.atan2(si, c)
        a.annotate("", xy=(12 * math.cos(th), 12 * math.sin(th)), xytext=(0, 0),
                   arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2))
        a.plot([0], [0], "o", color=INK, ms=3)
        a.set_title(f"{name}\nR = {R:.2f}", fontsize=9, color=INK)
        a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([]); a.grid(False)
        for sp in a.spines.values():
            sp.set_visible(False)
        a.set_xlim(-16, 16); a.set_ylim(-16, 16)
    fig.suptitle("4 層目のコアに入った配置（点）と、その平均の向き（矢印）。同じ問題", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(os.path.join(D, "fig_map.png"), dpi=200); plt.close(fig)


def count():
    rows = json.load(open(os.path.join(D, "eval.json")))["rows"]
    fig, ax = plt.subplots(1, 3, figsize=(9.6, 3.4), sharey=True)
    for a, f, lab, rho in ((ax[0], "count_n1.jsonl", "1 層", 0.59), (ax[1], "count_n2.jsonl", "2 層", 0.72),
                           (ax[2], "count.jsonl", "3 層", 0.55)):
        cnt = {r["s"]: r["count"] for r in load(f) if r.get("complete")}
        for grp, col, name in (((9, 10), BLUE, "n = 9, 10"), ((13, 14), ORANGE, "n = 13, 14")):
            r = [x for x in rows if x["n"] in grp and x["s"] in cnt]
            a.scatter([cnt[x["s"]] for x in r], [x["cad_core"] for x in r], s=20, color=col, edgecolor="white",
                      lw=0.8, label=name, zorder=3)
        a.set_xscale("log"); a.set_yscale("log")
        a.set_xlabel(f"穴のない{lab}の数（Ganak）")
        a.set_title(f"{lab}: 順位相関 {rho:.2f}", fontsize=10, color=INK, loc="left")
    ax[0].set_ylabel("CaDiCaL のコアの節数")
    ax[2].legend(frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(os.path.join(D, "fig_count.png"), dpi=200); plt.close(fig)


if __name__ == "__main__":
    hard(); cmap(); count()
