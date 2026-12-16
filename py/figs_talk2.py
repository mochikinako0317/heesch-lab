"""Figures for the T-0050 decks (polyhexes, SAT) -> ~/projects/research-talks/assets/heesch2/ (or argv[1]).
Run with HEESCH_GRID=hex."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

from poly import dec, orientations
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/projects/research-talks/assets/heesch2")
os.makedirs(OUT, exist_ok=True)
for f in font_manager.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK", "NotoSansJP", "IPAexGothic", "ipaexg", "TakaoPGothic")):
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break
BLUE, ORANGE, INK, INK2, GRID, GRAY = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#b9b9b9"
LEVELS = ["#f47230", "#0b4f9c", "#257de0", "#7fb3ec", "#c5dcf6"]  # centre, levels 1..4 (dark -> light)
plt.rcParams.update({"axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "font.size": 13})
J = lambda p: [json.loads(l) for l in open(os.path.join(ROOT, p))]
R3 = math.sqrt(3)


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)


def centre(q, r):
    return q + r / 2, r * R3 / 2


def draw_hex_tiles(ax, tiles, colors, lw=1.4):
    """Pointy-top hexagons in axial coordinates; white lines between different tiles."""
    owner = {c: i for i, T in enumerate(tiles) for c in T}
    rad = 1 / R3
    for i, T in enumerate(tiles):
        for q, r in T:
            x, y = centre(q, r)
            pts = [(x + rad * math.cos(math.radians(30 + 60 * k)), y + rad * math.sin(math.radians(30 + 60 * k)))
                   for k in range(6)]
            ax.add_patch(plt.Polygon(pts, facecolor=colors[i], edgecolor=colors[i], lw=0.3))
    dirs = [((1, 0), 0), ((0, 1), 60), ((-1, 1), 120), ((-1, 0), 180), ((0, -1), 240), ((1, -1), 300)]
    for (q, r), i in owner.items():
        x, y = centre(q, r)
        for (dq, dr), ang in dirs:
            if owner.get((q + dq, r + dr)) != i:
                a1, a2 = math.radians(ang - 30), math.radians(ang + 30)
                ax.plot([x + rad * math.cos(a1), x + rad * math.cos(a2)], [y + rad * math.sin(a1), y + rad * math.sin(a2)],
                        color="white", lw=lw, solid_capstyle="round")
    ax.set_aspect("equal")
    ax.axis("off")
    ax.autoscale_view()


def fig_witness():
    r = [x for x in load_census(11) if x["tiles"] is False and x.get("hc") == 4][0]
    sh = dec(r["s"])
    ors = orientations(sh)
    tiles, cols = [list(sh)], [LEVELS[0]]
    for T, lv in sorted(r["wit"], key=lambda t: t[1]):
        o, dx, dy = T
        tiles.append([(x + dx, y + dy) for x, y in ors[o]])
        cols.append(LEVELS[lv])
    fig, ax = plt.subplots(figsize=(6.4, 6.4))
    draw_hex_tiles(ax, tiles, cols, lw=1.0)
    fig.savefig(os.path.join(OUT, "fig_hex_witness.png"), dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)
    print("witness tiles", len(tiles) - 1, "shape", r["s"])


def fig_g1():
    rows = []
    for n in (8, 9, 10):
        rows += J("results/carve/prereg5_g1_hex_n%d.jsonl" % n)
    rows += J("results/carve/prereg6_g1_hex_n11.jsonl")
    seen, uniq = set(), []
    for r in rows:
        if r["s"] not in seen:
            seen.add(r["s"])
            uniq.append(r)
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    rng = np.random.default_rng(0)
    INF = 2.6
    for k, h in enumerate((1, 2, 3, 4)):
        v = np.array([INF if r["g1"] is None else r["g1"] for r in uniq if r["hc"] == h])
        x = k + rng.uniform(-0.28, 0.28, len(v)) if len(v) > 1 else np.array([k])
        ax.scatter(x, v, s=14 if len(v) > 1 else 60, color=ORANGE if h >= 3 else BLUE, alpha=0.45 if len(v) > 1 else 1,
                   edgecolor="none", zorder=3)
        fin = v[v < INF]
        med = np.median(v)
        ax.plot([k - 0.34, k + 0.34], [med, med], color=INK, lw=2.2, zorder=4)
        ax.text(k, -0.32, "%d 個" % len(v), ha="center", color=INK2, fontsize=11)
        ax.text(k + 0.37, med, "%.2g" % med if med < INF else "∞", va="center", color=INK, fontsize=11)
    ax.axhline(INF - 0.25, color=GRAY, lw=0.8, ls=":")
    ax.set_xticks(range(4))
    ax.set_xticklabels(["Hc = 1", "Hc = 2", "Hc = 3", "Hc = 4"])
    ax.set_yticks([0, 0.5, 1, 1.5, 2, INF])
    ax.set_yticklabels(["0", "0.5", "1", "1.5", "2", "∞"])
    ax.set_ylim(-0.45, 2.8)
    ax.set_ylabel("g1（1 個あたりの空きマス）")
    clean(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_hex_g1.png"), dpi=200, transparent=True)
    plt.close(fig)


def fig_corona():
    l1 = {"E": [0, 0], "N": [0, 0]}
    for n in (8, 9):
        for o in J("results/carve/witk1_hex_n%d.jsonl" % n):
            for x in o["rand"]:
                if x["ext"] is None:
                    continue
                key = "E" if x["ext"] else "N"
                l1[key][0] += x["g"] is not None
                l1[key][1] += 1
    E2, N2 = [], []
    for p in ("results/carve/corona2_rep_hex_n8_10.jsonl", "results/carve/corona2_rep_hex_p6.jsonl"):
        for o in J(p):
            for x in o["patches"]:
                (E2 if x["ext"] is True else N2 if x["ext"] is False else []).append(x["rep"])
    fig, axs = plt.subplots(1, 2, figsize=(9.2, 4.2))
    ax = axs[0]
    vals = [l1["E"][0] / l1["E"][1], l1["N"][0] / l1["N"][1]]
    ax.bar([0, 1], vals, color=[ORANGE, GRAY], width=0.6)
    for i, (v, (a, b)) in enumerate(zip(vals, (l1["E"], l1["N"]))):
        ax.text(i, v + 0.02, "%d%%\n(%d/%d)" % (round(100 * v), a, b), ha="center", color=INK, fontsize=11)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["2 層目へ延びる", "延びない"])
    ax.set_ylim(0, 1.15)
    ax.set_title("1 層目：周期的に繰り返せる割合", fontsize=13, color=INK)
    clean(ax)
    ax = axs[1]
    vals = [np.mean(E2), np.mean(N2)]
    ax.bar([0, 1], vals, color=[ORANGE, GRAY], width=0.6)
    for i, (v, m) in enumerate(zip(vals, (len(E2), len(N2)))):
        ax.text(i, v + 0.02, "%.2f\n(%d 個)" % (v, m), ha="center", color=INK, fontsize=11)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["3 層目へ延びる", "延びない"])
    ax.set_ylim(0, 0.8)
    ax.set_title("2 層目：近傍の繰り返し度 rep（平均）", fontsize=13, color=INK)
    clean(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_hex_corona.png"), dpi=200, transparent=True)
    plt.close(fig)
    print("level2 E", len(E2), "N", len(N2))


def fig_sat():
    R = J("results/bench/bench.jsonl")
    names = [("cpsat", "CP-SAT"), ("kissat", "Kissat"), ("ae-kissat-mab", "AE-Kissat-MAB"), ("cadical", "CaDiCaL（外部）"),
             ("cryptominisat5", "CryptoMiniSat"), ("pysat:cadical195", "CaDiCaL（逐次）"), ("pysat:glucose4", "Glucose（逐次）")]
    by = {}
    for r in R:
        by.setdefault(r["solver"], {})[(r["s"], r["k"], r["mode"])] = r
    common = set.intersection(*[set(v) for v in by.values()])
    ok = lambda r: r["status"] in (True, False)
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    y = np.arange(len(names))
    a = [sum(ok(by[s][k]) for k in common) for s, _ in names]
    b = [sum(ok(by[s + "+ph"][k]) for k in common) if s + "+ph" in by else None for s, _ in names]
    ax.barh(y + 0.2, a, height=0.38, color=GRAY, label="穴を後から切る")
    ax.barh([yy - 0.2 for yy, bb in zip(y, b) if bb is not None], [bb for bb in b if bb is not None], height=0.38,
            color=BLUE, label="＋穴の対の節")
    for yy, v in zip(y, a):
        ax.text(v + 0.8, yy + 0.2, str(v), va="center", color=INK, fontsize=10)
    for yy, v in zip(y, b):
        if v is not None:
            ax.text(v + 0.8, yy - 0.2, str(v), va="center", color=INK, fontsize=10)
    ax.set_yticks(y)
    ax.set_yticklabels([n for _, n in names])
    ax.invert_yaxis()
    ax.set_xlim(0, 96)
    ax.set_xlabel("解けた数（%d 問中、各 300 秒）" % len(common))
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_sat_lazy.png"), dpi=200, transparent=True)
    plt.close(fig)
    H = J("results/bench/hard.jsonl")
    tot = {}
    for r in H:
        tot[r["solver"]] = tot.get(r["solver"], 0) + r["sec"]
    order = sorted(tot, key=tot.get)
    lab = {"kissat": "Kissat 4.0.4", "ae-kissat-mab": "AE-Kissat2025-MAB", "cadical": "CaDiCaL",
           "cryptominisat5": "CryptoMiniSat 5.11"}
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.barh(range(len(order)), [tot[s] for s in order], color=BLUE, height=0.55)
    for i, s in enumerate(order):
        ax.text(tot[s] + 15, i, "%d 秒" % round(tot[s]), va="center", color=INK, fontsize=11)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([lab[s] for s in order])
    ax.invert_yaxis()
    ax.set_xlim(0, max(tot.values()) * 1.2)
    ax.set_xlabel("32 問の合計時間（全問正解、1 回ずつ）")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_sat_hard.png"), dpi=200, transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    fig_witness()
    fig_g1()
    fig_corona()
    fig_sat()
