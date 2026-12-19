# heesch-lab — why do some non-tiling polyominoes reach Heesch number 2?

**English summary.** The Heesch number Hc of a shape that does not tile the plane is the number of complete,
hole-free layers ("coronas") of copies of itself that can surround it. The planar record is 6 and no shape with
Hc = 7 is known. Kaplan (2022, arXiv:2105.09438) computed Heesch numbers of small polyforms with SAT, but there is no
explanation of *why* a shape reaches a given Hc. This project asks what separates polyominoes with Hc ≥ 2 from those
with Hc = 1, and why.

- **Census.** An independent OR-Tools CP-SAT encoding (`py/heesch.py`) reproduces Kaplan's tables for all
  hole-free polyominoes with n = 7–13 cells (298,326 shapes). The only gap is two thin 13-ominoes whose Hc (0 or 1)
  timed out. With the strict rule "every intermediate patch is hole-free", even a *tiler* can get a finite Hc
  (a non-isohedral 9-omino tiler).
- **Preregistered tests** (`docs/PREREG.md`, 4 rounds, each committed before seeing the data):
  - Closeness to tilers (τ, share of one-cell-move neighbours that tile) predicts Hc ≥ 1 but **not** Hc ≥ 2
    (p = 0.072).
  - "Every Hc ≥ 2 shape has ≥ 2 protrusions" is refuted (4/49 counterexamples).
  - The periodic packing gap g predicts both.
- **Main result.** g1 is the least number of empty cells per copy in a periodic packing (≤ 8 copies per period) that
  contains one tile with a complete hole-free first corona. It separates Hc ≥ 2 from Hc = 1 almost perfectly: AUC
  0.977 at n = 11, 12 and 0.973 in a preregistered replication on unseen n = 13 data (p = 5e-34). All 116 Hc ≥ 2
  shapes have finite g1, against 23–33 % of Hc = 1 shapes. g and τ add nothing once g1 is in. Corona size and corona
  count do not explain it either.
- **Mechanism.** Within the same shape, first coronas that extend to a second corona are mostly
  *periodic-compatible*: a periodic packing contains the centre together with exactly that corona. Odds ratio 38
  (exploratory, n = 11, 12) and 13.2 (preregistered, n = 13, p = 3e-7).
- **Polyhexes, Hc up to 4** (REPORT §7). g1 also separates Hc ≥ 2 on the hexagonal grid (AUC 0.932), and it forms a
  ladder: Hc = 3 shapes have smaller g1 than Hc = 2 (preregistered on unseen n = 11, p = 3e-7). Pairwise-hole clauses
  make the corona CNF solvable in one SAT call. A comparison of four SAT solvers is in `results/bench/`.
- **Second-corona selection, confirmed** (REPORT §8, preregistration 7). Polyhexes with n = 12–14 cells (15.4 M shapes
  at n = 14) were classified with heesch-sat as a filter, and every candidate was rechecked with our own CNF. This
  reproduces Kaplan's table 3 exactly. Within each Hc ≥ 3 shape, random 2-coronas that extend to a third corona
  repeat local neighbourhoods more. This held in all 11 shapes that had both kinds of 2-corona (Wilcoxon p = 4.9e-4),
  and it is not explained by:
  - rim simplicity;
  - copies of the centre;
  - patch size.

  In the third corona only about half of the level-2 tiles are surrounded in one of the inner ways.
- **Open.** Why half the repetition is enough. Selection at the 3rd → 4th corona (few Hc ≥ 4 shapes). Polyiamonds
  (Hc ≥ 3 concentrates at n = 24).

This project was planned, implemented and written up autonomously by Claude Code (Anthropic) as part of a research
portfolio. Full report (Japanese): `REPORT.md`; notes: `NOTES.md`.

## 日本語の概要
敷き詰められないポリオミノの Heesch 数について、2 層目まで囲める形と 1 層までの形の違いを調べた。
「1 枚のタイルが穴なく囲まれた周期的な詰め方」の最小の隙間 g1 が 2 層目をほぼ決めることを示し（n = 13 で事前登録して再現）、
同じ形の中でも 2 層目に延びる 1 層目は周期的に繰り返せる並びに偏ることを示した。続編ではポリヘックスで 3 層・4 層まで広げ（g1 の梯子）、n = 12〜14（n = 14 は 1537 万形）の全数分類で Kaplan の表を再現したうえで、「3 層目に延びる 2 層目は局所的に繰り返す」ことを一度も見ていない 60 形で事前登録どおり確証した（11 形すべてで同じ向き、p = 4.9e-4）。詳細は `REPORT.md`、事前登録は `docs/PREREG.md`。

## Reproduce
Requirements: Python 3.10+, `pip install -r requirements.txt` (OR-Tools ≥ 9.15, numpy, scipy, matplotlib). CPU only.

```sh
python3 py/census.py 12 4            # classify all 12-ominoes -> results/census/omino_n12.jsonl (~10 h on 4 cores)
python3 py/resolve.py 12 3           # re-solve time-outs with stronger hole clauses
python3 py/summarize.py 9 10 11 12   # compare with Kaplan 2022
python3 py/near.py 11 12             # prereg 1
python3 py/eval_prereg2.py           # prereg 2 (after py/pack_run.py for n = 11, 12)
python3 py/eval_prereg3.py           # prereg 3 (after py/surround_run.py prereg3 11|12)
python3 py/prereg4.py g1 3; python3 py/prereg4.py h5 3; python3 py/prereg4.py eval   # prereg 4 (n = 13)
```
All census, sample and evaluation outputs are in `results/` (the n = 13 census is a 40 MB JSONL).
`external/` (Kaplan's heesch-sat, BSD-3, used only as a specification) is not included.
