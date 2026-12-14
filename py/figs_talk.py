"""Figures for the research-talks decks -> ~/projects/research-talks/assets/heesch/ (or argv[1])."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

import carve
from poly import dec, orientations
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/projects/research-talks/assets/heesch")
os.makedirs(OUT, exist_ok=True)
for f in font_manager.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK", "NotoSansJP", "IPAexGothic", "ipaexg", "TakaoPGothic")):
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break
BLUE, ORANGE, INK, INK2, GRID, GRAY = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#b9b9b9"
plt.rcParams.update({"axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "font.size": 13})
J = lambda p: [json.loads(l) for l in open(os.path.join(ROOT, p))]


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)


def draw_tiles(ax, tiles, colors, empty=(), lw=1.6):
    """tiles: list of cell lists; draws filled cells and tile outlines (edges between different owners)."""
    owner = {}
    for i, T in enumerate(tiles):
        for c in T:
            owner[c] = i
    for i, T in enumerate(tiles):
        for x, y in T:
            ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=colors[i], edgecolor="none"))
    for x, y in empty:
        ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor="#222222", edgecolor="none"))
    for (x, y), i in owner.items():
        for dx, dy, seg in ((1, 0, ((x + 1, y), (x + 1, y + 1))), (-1, 0, ((x, y), (x, y + 1))),
                            (0, 1, ((x, y + 1), (x + 1, y + 1))), (0, -1, ((x, y), (x + 1, y)))):
            if owner.get((x + dx, y + dy)) != i:
                ax.plot(*zip(*seg), color="white", lw=lw, solid_capstyle="butt")
    ax.set_aspect("equal")
    ax.axis("off")


# 1. share with finite g1 by Hc group: n = 11-12 (prereg 3) and n = 13 (prereg 4)
p3 = J("results/carve/g1_n11_prereg3.jsonl") + J("results/carve/g1_n12_prereg3.jsonl")
p4 = J("results/carve/g1_n13_prereg4.jsonl")
fig, ax = plt.subplots(figsize=(7.2, 4.6))
groups = [("Hc = 0", lambda r: r["hc"] == 0), ("Hc = 1", lambda r: r["hc"] == 1), ("Hc ≥ 2", lambda r: r["hc"] >= 2)]
for k, (data, col, lab) in enumerate(((p3, GRAY, "n = 11, 12（事前登録 3）"), (p4, BLUE, "n = 13（事前登録 4、新しいデータ）"))):
    for j, (gname, f) in enumerate(groups):
        rows = [r for r in data if f(r)]
        v = np.mean([r["g1"] is not None for r in rows])
        ax.bar(j + (k - 0.5) * 0.38, v * 100, 0.36, color=col, label=lab if j == 0 else None)
        ax.text(j + (k - 0.5) * 0.38, v * 100 + 2, "%d/%d" % (sum(r["g1"] is not None for r in rows), len(rows)),
                ha="center", fontsize=11, color=INK)
ax.set_xticks(range(3), [g for g, _ in groups])
ax.set_ylabel("囲まれたタイルを含む周期充填がある（%）")
ax.set_ylim(0, 112)
ax.legend(frameon=False, loc="upper left", fontsize=11)
clean(ax)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_g1.png"), dpi=160)
plt.close(fig)

# 2. corona level: share of periodic-compatible first coronas, extendable vs not
fig, ax = plt.subplots(figsize=(7.2, 4.6))
for k, (path, col, lab) in enumerate((("results/carve/witness_periodic.jsonl", GRAY, "n = 11, 12（探索）"),
                                      ("results/carve/witness_n13_prereg4.jsonl", BLUE, "n = 13（事前登録 4）"))):
    d = J(path)
    for j, ext in enumerate((True, False)):
        xs = [g is not None for r in d for e, g in zip(r["ext_rand"], r["g_rand"]) if e is ext]
        ax.bar(j + (k - 0.5) * 0.38, 100 * np.mean(xs), 0.36, color=col, label=lab if j == 0 else None)
        ax.text(j + (k - 0.5) * 0.38, 100 * np.mean(xs) + 2, "%d/%d" % (sum(xs), len(xs)), ha="center", fontsize=11)
ax.set_xticks(range(2), ["2 層目に延びる 1 層目", "延びない 1 層目"])
ax.set_ylabel("周期的に繰り返せる（%）")
ax.set_ylim(0, 105)
ax.legend(frameon=False, loc="upper right", fontsize=11)
clean(ax)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_corona.png"), dpi=160)
plt.close(fig)

# 3. the n = 10 Hc 2 shape: its g1 packing (m 8, 9x9 torus, 1 empty cell per period), centre and its 1-corona highlighted
s10 = "0,0;0,1;0,2;0,3;1,1;1,3;2,3;3,3;3,4;4,4"
sh = dec(s10)
ors = orientations(sh)
sols = carve.surround_packings(ors, 10, 8, 9, 0, 9, cap=1)
sol = sols[0]
tiles, empty = [], set()
cov = set()
for oi, tx, ty in sol:
    for i in range(-2, 3):
        for j in range(-2, 3):
            T = [(x + tx + 9 * i, y + ty + 9 * j) for x, y in ors[oi]]
            tiles.append(T)
            cov.update(T)
lo, hi = -6, 16
tiles = [T for T in tiles if all(lo <= x < hi and lo <= y < hi for x, y in T)]
empty = [(x, y) for x in range(lo, hi) for y in range(lo, hi) if (x, y) not in cov]
centre = [i for i, T in enumerate(tiles) if sorted(T) == sorted(ors[0])][0]
from poly import halo
hz = set(halo(tiles[centre]))
cols = []
for i, T in enumerate(tiles):
    cols.append(ORANGE if i == centre else ("#7fb2ee" if hz & set(T) else "#d9d9d9"))
fig, ax = plt.subplots(figsize=(6.4, 6.4))
draw_tiles(ax, tiles, cols, empty, lw=1.3)
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_packing10.png"), dpi=160)
plt.close(fig)

# 4. a Hc 2 witness (n = 11): levels 0, 1, 2
r = [r for r in load_census(11) if r["tiles"] is False and r["hc"] >= 2][0]
sh = dec(r["s"])
ors = orientations(sh)
tiles = [list(sh)] + [[(x + dx, y + dy) for x, y in ors[oi]] for (oi, dx, dy), lv in r["wit"]]
lev = [0] + [lv for _, lv in r["wit"]]
pal = {0: ORANGE, 1: "#5b9ae6", 2: "#bcd6f5"}
fig, ax = plt.subplots(figsize=(6.4, 6.4))
draw_tiles(ax, tiles, [pal[l] for l in lev], lw=1.6)
xs = [x for T in tiles for x, _ in T]
ys = [y for T in tiles for _, y in T]
ax.set_xlim(min(xs) - 1, max(xs) + 2)
ax.set_ylim(min(ys) - 1, max(ys) + 2)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_witness11.png"), dpi=160)
plt.close(fig)

# 5. tau by Hc (prereg 1, n = 11, 12)
rows = json.load(open(os.path.join(ROOT, "results/near/rows_11_12.json")))
fig, ax = plt.subplots(figsize=(7.2, 4.6))
data = [[r["tau"] for r in rows if (r["hc"] >= 2 if h == 2 else r["hc"] == h)] for h in (0, 1, 2)]
bp = ax.boxplot(data, widths=0.5, showfliers=False, patch_artist=True, medianprops={"color": INK})
for b, c in zip(bp["boxes"], (GRAY, "#7fb2ee", BLUE)):
    b.set_facecolor(c)
    b.set_edgecolor(INK2)
ax.set_xticks([1, 2, 3], ["Hc = 0\n(%d)" % len(data[0]), "Hc = 1\n(%d)" % len(data[1]), "Hc ≥ 2\n(%d)" % len(data[2])])
ax.set_ylabel("τ：1 手で届く形のうちタイラーの割合")
clean(ax)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_tau.png"), dpi=160)
plt.close(fig)
print("ok", OUT)
