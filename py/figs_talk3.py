"""Figures for the T-0052 decks -> ~/projects/research-talks/assets/heesch3/ (or argv[1]). Run with HEESCH_GRID=hex."""
import glob
import json
import math
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import figs_talk2 as F
import matplotlib.pyplot as plt
import local_rep
import witness_k
from poly import dec, orientations

ROOT = F.ROOT
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/projects/research-talks/assets/heesch3")
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, INK, INK2, GRAY = F.BLUE, F.ORANGE, F.INK, F.INK2, F.GRAY


def fig_h9a():
    ev = json.load(open(os.path.join(ROOT, "results/carve/prereg7_eval.json")))
    d = sorted(ev["H9a"]["detail"], key=lambda r: r["rep_E3"] - r["rep_notE3"])
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    for i, r in enumerate(d):
        ax.plot([r["rep_notE3"], r["rep_E3"]], [i, i], color=GRAY, lw=2, zorder=1)
        ax.scatter([r["rep_notE3"]], [i], s=70, color="white", edgecolor=INK2, lw=1.6, zorder=2)
        ax.scatter([r["rep_E3"]], [i], s=70, color=BLUE, edgecolor="white", lw=1.5, zorder=3)
        ax.text(-0.03, i, "n = %d" % r["n"], ha="right", va="center", fontsize=11, color=INK2)
    ax.set_yticks([])
    ax.set_xlim(-0.2, 0.75)
    ax.set_xlabel("rep（1 層目までの近傍が繰り返す度合い）の形ごとの平均")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.xaxis.grid(True, color=F.GRID)
    ax.set_axisbelow(True)
    ax.scatter([], [], s=70, color="white", edgecolor=INK2, lw=1.6, label="3 層目へ延びない 2 層")
    ax.scatter([], [], s=70, color=BLUE, label="延びる 2 層")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_h9a.png"), dpi=200, transparent=True)
    plt.close(fig)


def mech_data():
    from statsmodels.discrete.conditional_models import ConditionalLogit
    rows = [json.loads(l) for f in sorted(glob.glob(os.path.join(ROOT, "results/carve/corona2_mech_*.jsonl"))) for l in open(f)]
    y, X, g = [], [], []
    keys = ["rep", "rim_types", "perim", "same"]
    for i, r in enumerate(rows):
        for p in r["patches"]:
            y.append(int(p["ext"]))
            X.append([p[k] for k in keys])
            g.append(i)
    y, X, g = np.array(y), np.array(X, float), np.array(g)
    X = (X - X.mean(0)) / X.std(0)
    ll0 = sum(-math.log(comb(int((g == i).sum()), int(y[g == i].sum()))) for i in set(g))
    gain = {k: ConditionalLogit(y, X[:, [j]], groups=g).fit(disp=0).llf - ll0 for j, k in enumerate(keys)}
    both = ConditionalLogit(y, X[:, [0, 1]], groups=g).fit(disp=0).llf - ll0
    return gain, both, np.corrcoef(X.T)[0, 1]


def fig_mech():
    gain, both, r = mech_data()
    lab = {"rep": "rep（近傍の繰り返し）", "perim": "外周の長さ", "same": "中心と同じ近傍の割合", "rim_types": "外周の近傍の種類数"}
    ks = sorted(gain, key=gain.get)
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    ax.barh(range(len(ks)), [gain[k] for k in ks], color=[BLUE if k == "rep" else GRAY for k in ks], height=0.6)
    for i, k in enumerate(ks):
        ax.text(gain[k] + 1, i, "%.0f" % gain[k], va="center", fontsize=12, color=INK)
    ax.set_yticks(range(len(ks)))
    ax.set_yticklabels([lab[k] for k in ks])
    ax.set_xlabel("1 変数だけで当てたときの対数尤度の改善（形の中の比較）")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.xaxis.grid(True, color=F.GRID)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_mech.png"), dpi=200, transparent=True)
    plt.close(fig)
    print("mech gain", {k: round(v, 1) for k, v in gain.items()}, "rep+rim", round(both, 1), "corr rep-rim %.2f" % r)


def fig_reuse():
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/carve/corona3_reuse_hex.jsonl"))]
    v = sorted(np.mean([q["reuse"] for q in r["res"]]) for r in rows if r["k"])
    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    rng = np.random.default_rng(1)
    ax.scatter(v, rng.uniform(-0.25, 0.25, len(v)), s=60, color=BLUE, edgecolor="white", lw=1.2)
    m = float(np.median(v))
    ax.axvline(m, color=ORANGE, lw=2)
    ax.text(m + 0.01, 0.38, "中央値 %.0f%%" % (100 * m), color=INK, fontsize=12)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(-0.5, 0.55)
    ax.set_yticks([])
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("3 層目を作ったとき、2 層目のタイルが内側と同じ囲まれ方をする割合（延びた 2 層 29 個）")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_reuse.png"), dpi=200, transparent=True)
    plt.close(fig)


def fig_patches():
    """One n = 14 shape: an extending 2-patch with high rep next to a non-extending one with rep 0 and the same size."""
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/carve/corona2_mech_hex_prereg7_n14.jsonl"))]
    best = None
    for r in rows:
        for i, p in enumerate(r["patches"]):
            if p["ext"]:
                alt = [j for j, q in enumerate(r["patches"]) if not q["ext"] and q["rep"] == 0 and q["tiles"] == p["tiles"]]
                if alt and (best is None or p["rep"] > best[2]):
                    best = (r, i, p["rep"], alt[0])
    r, i, _, j = best
    sh = dec(r["s"])
    pats = witness_k.sample_patches(sh, 2, 100, 3)
    ors = orientations(sh)
    fig, axs = plt.subplots(1, 2, figsize=(10, 5))
    pal = ["#0b4f9c", "#257de0", "#7fb3ec", "#3a9e8f", "#8bc8bd"]
    for ax, k, ttl in ((axs[0], i, "3 層目へ延びる（rep %.2f）"), (axs[1], j, "延びない（rep %.2f）")):
        tiles = {0: [list(sh)]}
        for (o, dx, dy), lv in pats[k]:
            tiles.setdefault(lv, []).append([(x + dx, y + dy) for x, y in ors[o]])
        patch = [cs for lv in sorted(tiles) for cs in tiles[lv]]
        cen = local_rep.nbhd_type(sh, tiles[0][0], patch)
        t1 = [local_rep.nbhd_type(sh, cs, patch) for cs in tiles[1]]
        allt = [cen] + t1
        rep_types = [t for t in dict.fromkeys(allt) if allt.count(t) > 1]
        col = {t: pal[n % len(pal)] for n, t in enumerate(rep_types)}
        cols = [ORANGE] + [col.get(t, "#9a9a9a") for t in t1] + ["#e4e4e4"] * len(tiles.get(2, []))
        F.draw_hex_tiles(ax, tiles[0] + tiles[1] + tiles.get(2, []), cols, lw=1.0)
        types = len(set(allt))
        ax.set_title(ttl % (1 - (types - 1) / len(t1)), fontsize=14, color=INK)
    fig.text(0.5, 0.02, "橙＝中心、青緑系＝同じ近傍を持つ 1 層目のタイル（同じ色どうしが同じ囲まれ方）、灰＝1 回きり、薄灰＝2 層目",
             ha="center", fontsize=11, color=INK2)
    fig.savefig(os.path.join(OUT, "fig_patches.png"), dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)
    print("patch shape", r["s"], "ext idx", i, "alt idx", j)


if __name__ == "__main__":
    fig_h9a()
    fig_mech()
    fig_reuse()
    fig_patches()
