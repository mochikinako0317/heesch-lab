# heesch-lab NOTES（時系列）

research-portfolio T-0003。目的: Heesch 数の高い非タイラーはどんな構造を持つか、なぜ高いのか（記録 7 の探索は副目標）。

## 2026-12-13

- 着手時の再確認: 平面の記録は 6（Bašić 2021）のまま。競合 HALO（GitHub、heesch-sat + 学習評価器、README の最良は Hc = 4）。Kaplan のブログ・論文に「なぜ高いか」の説明はない。近い記述は 2 つ: Kaplan 2026 のコメント（層を重ねると凹みが凸より余り、次の層で埋めきれない＝非タイラーの理由）、読者 Tulleken 2017（Heesch 2 の形はすべて突起 ≥ 2）。
- **道具の制約**: cryptominisat の `~/.local/opt` へのビルドと `pip install python-sat` は、Claude Code の自動許可判定で拒否された。回避はせず、既に入っていた OR-Tools CP-SAT で Kaplan 2022 の符号化を独自に実装（py/heesch.py）。heesch-sat は external/ に clone して仕様として読んだだけ（ビルドしていない）。
- 実装: 置き方 × 層の変数、重なりなし、層 < k の各コピーのハロー（8 近傍）が層 ≤ +1 で覆われる、層 i ≥ 2 は層 i−1 に接し層 ≤ i−2 に接しない、穴は 1〜3 セルを事前の節で禁止し、それ以上は解いてから切る（遅延）。
- 小さな穴の事前節で 7 倍速くなった（1 つの解で穴の切り直しが 730 回、という形があった）。
- **定義上の発見**: n = 9 で、Kaplan の表（非タイラー 198）より 1 個多い「Hc = 3 の非タイラー」が出た。これは 1 周期 8 個で敷き詰められるタイラー（0,0;0,1;1,1;1,3;1,4;1,5;2,1;2,2;2,3）。実際の敷き詰めをグラフ距離で層に分けると、層 ≤ 3 の部分に 9 セルの「ポケット」（層 3 だけに囲まれ層 4 で埋まるタイル）ができ、どの層も円板という厳密な定義では 4 層目が UNSAT。つまり **厳密な Hc は、タイラーでも有限になりうる**（「Hc が有限 ⇒ 敷き詰めない」は成り立たない）。Kaplan は Myers のタイラー一覧で事前にタイラーを除いていたので表には影響しない。
  - 帰結（要確認）: Epoch の問題の条件は「isohedral に敷き詰められない」こと。非 isohedral のタイラーで厳密な Hc ≥ 7 のものがあれば検証器を通ってしまう。この 9-omino が isohedral かは未確認。
- そこで判定を論理的に分けた: 非タイラーの証明 = 穴の規則なしの k 層が UNSAT（どの敷き詰めもグラフ距離で層に分ければこの問題を満たすので）。タイラーの証明 = トーラス上の周期的な敷き詰め（1 周期 8 個まで）。Hc・Hh は証明済みの非タイラーだけで計算。n = 7, 8, 9 で Kaplan の表 1・2 と完全一致。
- ここまで Hfree（穴の規則なし）= Hh（外側の穴を許す）が全部の非タイラーで成立（n ≤ 9）。
- 探索的（事前登録の対象外）: n = 9 で τ（1 手近傍のタイラー割合）は Hc = 0, 1, 2 で 0.77, 0.80, 0.78。どの群でもほとんどの近傍がタイラー（n = 9 はタイラーが 84%）なので、n が小さいと近傍仮説は情報が少ない。
- 同じ 9-omino は **isohedral に敷き詰められない**（py/isohedral.py: 1 周期 1, 2, 4 個の敷き詰めはなく、8 個の 288 通りはすべて非 isohedral。対照の m = 1, 2, 4 のタイラー 9 個はすべて isohedral と判定）。正方格子の多角形の isohedral な敷き詰めは 1 周期 1, 2, 4, 8 個なので、この列挙で判定は完全。
- heesch-sat の本体（heesch.h の solve, getClauses, hasCorona, iterateUntilSimplyConnected）を読んだ:
  - 層を上げるとき、穴の規則なし（私の "free" と同じ）で UNSAT になるまで上げる。UNSAT になって初めて非タイラーとして Hc を出す。Hc = その下の層のうち、パッチ全体（最終の和）を穴なしにできる最大の層。途中の層の穴は調べない（穴は外側の層のタイルだけで囲まれる、という前提で節を作る）。
  - したがって **タイラーが有限の Hc を報告されることはない**（free が UNSAT にならず、最大層で inconclusive か周期的と判定）。Epoch の検証器の「isohedral でない」条件の抜け穴の心配は、この点では不要。
  - 私の厳密版（途中の層もすべて円板）は heesch-sat より厳しい。Kaplan の Hc に合わせるには「最終パッチだけ」の規則（`inner_holes=True`）を使う。n ≤ 9 では両者は一致した。n ≥ 10 では後から再計算して差を報告する。
- n = 10: Kaplan の表 1・2 と完全一致（非タイラー 1390、Hc 747/642/1、Hh 355/1020/15）。最終パッチ規則で再計算しても n = 8〜10 で Hc は変わらない。
- 9-omino（非 isohedral のタイラー）の最終パッチ規則での Hc: 層 1〜3 は可、層 4 は 1 時間以上かかり打ち切り（heesch-sat はタイラーに有限の Hc を出さないので優先度を下げた）。
- **新しい仮説（充填の欠損）**: 非タイラーの最良の周期的充填が 1 コピーあたり g 個の空きセルを残すなら、穴のない k 層のパッチ（面積 ∝ k²）は欠損 ∝ g k² を境界（∝ k）へ押し出す必要がある → Hc ≈ c / g。Kaplan の「凹みが余る」の定量版。先行研究: Džuklevski 2026（arXiv 2610.02579）の「密度」は 2 種類のタイルの個数比で、充填密度ではなく、上界の式も多形での検証もない。充填の欠損と Heesch 数の関係を調べた研究は見つからない。
- py/pack.py: 1 周期 m ≤ 4 個、面積 m n + h のトーラスに m 個詰められる最小の h/m。試しに n = 9 で Hc = 2 の 1 個は g = 1/3（最小）、Hc = 0, 1 は 1/2〜1。パイロット（n = 9 全部、n = 10 の標本、事前登録の対象外）を実行中。
- n = 11 の全数（初回、600 秒打ち切り）: 非タイラー 9472（Kaplan 9474）、未決 7（free 層 2 の打ち切り 3、Hc の打ち切り 3、free 5 層まで可で周期 8 個以内の敷き詰めなし 1）。計算時間の半分がこの 7 個。py/resolve.py（5 セル以下の穴を事前に禁止、トーラス 12 個まで、3 時間）で再計算する。n = 12 は 1 回の SAT を 120 秒で打ち切って再開（難しいものは後で resolve）。
- 充填の欠損のパイロット（探索的、n = 9 全部・n = 10 は Hc 0/1 各 150 と Hc 2）: 平均 g は Hc = 0 で 0.82 / 0.90、Hc = 1 で 0.59 / 0.62 と、予想の向きに差がある。Hc = 2 は n = 9 の 1 個が 1/3（小さい）だが、**n = 10 の 1 個は 1.25（大きい）で予想に反する**。g は m ≤ 4 での上界なので粗い。
- パイロットの追加分析（探索的）: ロジスティック回帰 [Hc ≥ 1] ~ g + 周長 + τ で、g は n = 9 で p ≈ 1e-6、n = 10 で p < 1e-6。周長は有意でなく（p 0.12, 0.49）、τ は弱い（p 0.02, 0.01）。g と周長の相関は 0.12〜0.22 と小さい。→ 事前登録 2（2485ce0）を n = 11, 12 の g を測る前にコミット。
- n = 10 の反例（Hc = 2 で g = 5/4）は、1 周期 8 個までで g を測り直し中（4 個では見えない密な充填があるか）。
- n = 11 の未決 7 個を resolve（5 セル以下の穴を事前に禁止すると、どれも数秒〜1 分で決着）: タイラー 2（1 周期 4 個、もう 1 つは **1 周期 12 個**で free 5 層以上）、非タイラー 5。合わせて **n = 11 は Kaplan の表 1・2 と完全一致**（非タイラー 9474、Hc 5807/3628/39、Hh 2820/6544/109/1）。free = Hh は n = 11 でも全非タイラーで成立。
- n = 10 の反例（Hc = 2、g = 5/4）は、1 周期 8 個まで調べると **g = 1/8**（9×9 の正方トーラスに 8 個、空き 1）。m ≤ 4 では見えない密な充填だった。事前登録 2 は m ≤ 4 で固定したまま判定し、m ≤ 8 は別に報告する（限界として記録）。
- n = 9 の Hc = 2（0,0;…;2,0）は 1 周期 8 個まででも g = 1/3（ただし一部の格子で 20 秒打ち切りがあり上界）。n = 9 の Hc = 1 にも g = 1/4 が 21 個あるので、g だけで 2 層目は決まらない、という見方と両立。

## 2026-12-13 n = 12 census done (queue2, HEESCH_LIMIT=120, 4 workers, 7480 s for the resumed part)
- 58937 free 12-ominoes: 23449 tilers (m: 1 2712, 2 18588, 4 2107, 6 7, 8 35), 35488 non-tilers = Kaplan exactly, 0 inconclusive.
- Hfree (= Hh) 17409/18038/41 = Kaplan Hh exactly.
- Hc 28562/6903/10 vs Kaplan 28572/6906/10: 13 shapes with Hc timeouts (12 at level 1, 1 at level 2). Kaplan's counts imply 10 → Hc 0, 3 → Hc 1. Re-solving with resolve.py 12.
- Wrote py/eval_prereg2.py (H3a/H3b/H3c, censoring rule for g = None at GMAX + 0.25, sensitivity run without timeout-bounded g), before seeing any n = 12 gap data.

## 2026-12-13 resolve n = 12, prereg 1, carving
- resolve.py 12: 13/13 settled (10 Hc 0, 3 Hc 1; slowest 2914 s). n = 12 now matches Kaplan exactly (Hc 28572/6906/10, Hh 17409/18038/41).
- Prereg 1 (see PREREG.md): H1 main not supported (p 0.072, right direction), sub-test and C1 supported (p < 1e-300), H2 refuted (4/49).
- Carving (exploratory, py/carve.py): Hp = Heesch level achievable using only tiles of one periodic packing (m <= 4, gap <= 1).
  Sanity: 3x3 square and L-tetromino tilings give Hp = 3. n = 9 pilot: Hc = 1 shapes 2/40 Hp = 1; the Hc = 2 shape Hp = 0.
  Caveat found: with m <= 4 every period has a hole and a corona needs ~10 distinct tiles, so almost no tile is surrounded. Not evidence by itself.
- New measure g1 (carve.surround_gap): least gap of a periodic packing (m <= 8) that contains a tile with a valid hole-free 1-corona of
  packing tiles. First 4 shapes: the n = 9 Hc = 2 shape g1 = 1/3 (m 6); Hc = 1 shapes None, None, 2. Control: Hc = 0 must give None.
  Pilot on n = 9, 10 (40 Hc 1 + 10 Hc 0 + all Hc >= 2) running (surround_run.py).

## 2026-12-13 prereg 2 + 3 evaluated (see PREREG.md); corona-size confound (exploratory)
- Prereg 2: H3a/H3b/H3c all supported (H3c p 4e-17, Hc>=2 mean g 0.41 vs 0.81). Prereg 3: control ok, H4a p 6e-33,
  49/49 Hc>=2 have finite g1 vs 33% of Hc=1; AUC g1 0.977 vs g 0.826; g, tau not significant once g1 is in.
- Competing explanation (not preregistered): c1 = fewest tiles in a hole-free 1-corona (py/corona_size.py, heesch.py got an optional
  minimize_level hook; all 349 proven minimal). Hc>=2 has c1 4-6 only (11/31/7); Hc=1 spreads 4-9. Among Hc=1, finite-g1 share falls with c1
  (0.80, 0.65, 0.36, 0.08, 0.05, 0.00 for c1 = 4..9), so c1 is a real confound of "finite". But:
  - logit [Hc>=2] ~ rank(g1) + c1 + n: rank(g1) p 1.9e-8, c1 p 0.2.
  - within c1 strata: AUC 0.873 (c1 4, 11 vs 5, p .011), 0.925 (c1 5, p 5e-12), 0.987 (c1 6, p 5e-7).
  - within finite g1 only (49 vs 99): median g1 0.375 vs 1.375, AUC 0.93, p 8e-18. So the value matters, not just existence.
- Next: depth-2 carving (carve.surround_gap depth=2): are the 2-corona witnesses themselves pieces of periodic packings? Testing n = 10 Hc 2.

## 2026-12-13 flexibility (N1) and witness periodicity (exploratory)
- Depth-2 carving of the n = 10 Hc 2 shape: in its best packing (g 1/8, m 8, 9x9 torus, 38 packings, all centres) carved level = 1 only.
  The m <= 12 depth-2 search hit a 15 min timeout; not pursued (too costly).
- N1 = number of valid hole-free 1-coronas (py/corona_count.py, CP-SAT enumeration, eager no-hole clauses up to 6 cells; first run
  without them hit the raw cap on holed coronas, giving 10 false zeros; rerun: 2 incomplete (lower bounds), 0 zeros).
  Hc>=2 median 312 vs Hc=1 median 10, AUC 0.909. logit: g1 alone loglik -46.4, logN1 alone -86.4, both -39.5
  (rank g1 p 1.7e-7, logN1 p 0.001). Within N1 strata g1 AUC 0.994 (N1 6-39) and 0.950 (N1 >= 40). Within finite g1, N1 AUC 0.851.
  -> flexibility helps but does not replace g1.
- Witness periodicity (py/witness_periodic.py): gw(C) = least gap of a periodic packing containing the centre and exactly the
  1-corona C. First shape (n 11): witness inner corona gw = 1/6, 10 random valid 1-coronas all None. Running on all 49 Hc>=2 shapes
  with 20 random coronas each, plus "does this corona extend to a 2-corona" for each random one.

## 2026-12-14〜15 n = 13 census and prereg 4
- census n = 13: 217117 shapes, 5.8 h (4 workers) + resolve (52 rows, 3 h limit). Non-tilers 178448, Hfree 100180/78048/219/1 = Kaplan; Hc>=2 = 67 = Kaplan.
  3 non-tilers kept Hc timeouts at level 1 (all hfree 1). One settled by complete 1-corona enumeration (38133, none hole-free) -> Hc 0.
  Two remain unresolved (Hc 0 or 1); excluded from the Hc 0/1 sampling frame (deviation recorded before sampling). 1 shape tiles=None (free >= 5, no torus <= 12).
- Prereg 4: all passed. H4' AUC 0.973 p 5e-34 (67/67 finite vs 22.7%); H5a OR 13.2 p 3e-7; H5b 18 shapes p 0.001. Weaker than exploratory (OR 38).

## 2026-12-15 T-0050 (hex) working notes
- SAT engines: py/cnf.py (CNF export, same encoding). Incremental python-sat CaDiCaL/Glucose solve the lazy hole-cut loop far faster than CP-SAT (bench: 85/86 vs 66/86 at 300 s). Non-incremental solvers (Kissat, AE-Kissat-MAB, external CaDiCaL) lose because every cut round restarts.
- Pairwise hole clauses (two copies that enclose a region E → one is absent or E is covered at that level) are sound and resolved the last two n=13 shapes in 2 s (Hc 1 and 0; heesch-sat agrees). n=13 now matches Kaplan completely.
- Hex census n=6–9 matches Kaplan Tables 3–4 (n=9 after resolving 2 timeouts with pairwise holes).
- g1 on hexes is almost always finite (24/25 Hc=1 at n=7), so prereg 5 uses the magnitude of g1.
- Level-2 periodicity: the 20-tile 2-patch of the n=7 Hc=3 hex is in no periodic packing with m <= 8 (witness or random). With mmax = 24 even the P=1 call did not finish in 20 min. Whole-patch periodicity is not usable beyond the first corona at feasible m; left open.
- depth=2 surround_gap (g2) is too slow (1 shape / 17 min).
- Prereg 5: all supported (results in docs/PREREG.md). Exploratory: within n = 10 the ladder AUC is 0.681 (p = 0.013); within Hc = 2, Hh = 3 shapes have smaller g1 than Hh = 2 (AUC 0.69, p = 0.004). Both are preregistered as prereg 6 on n = 11.
- Competing explanation for H5' (explore5.py, conditional logit within the 21 shapes that have both E and not E, 412 coronas): ext ~ P alone gives coefficient 4.1 (p 9e-8); orientations alone −0.86 (p 3e-4); tiles alone −1.47 (p 4e-7). With all three: P 3.47 (p 2e-4), orientations p 0.51, tiles p 0.17. Extendable coronas are smaller and use fewer orientations, but periodic compatibility is not reducible to these.
- **Correction of interpretation (2026-12-15, wide_check.py)**: of 12 random hex Hc = 1 shapes with g1 = ∞ at m <= 8, gap <= 2, 10 become finite at m <= 12, gap <= 3 (g1 1.27–3.0, periods 10–12; 1 timed out, 1 none). The two Hc = 2 "exceptions" are finite at m = 10 (1.0) and m = 12 (2.25). So "g1 finite or not" is mostly a search-window effect; the predictive content is the size of g1 (how cheaply a tile can be surrounded inside a periodic packing). The same check is running on the square-grid prereg 3 sample.

- H7c large sample (2026-12-16, exploratory; C2_R=100 C2_SEED=2, hex n = 9–11 Hc >= 3, 54 shapes, 5087 random hole-free 2-patches, ~1 h on 8 workers): 16 extend to level 3. 13 shapes have both; 11/13 positive, mean diff 0.327, Wilcoxon one-sided p = 6.1e-4, sign p = 0.011. Pooled rep 0.462 vs 0.067 (MW p = 5.6e-13). Conditional logit within shapes: rep 2.15 (p 1e-8), tiles p 0.60, l1 p 0.19. Tile-matched: 10/13 E3 patches above the same-tile-count mean. The selection effect on corona 2 looks real, but the shapes were already seen -> confirmatory test needs new shapes (T-0052).

## T-0052 (2026-12-16) — finding Hc >= 3 polyhexes at n = 12–13 without a full census
- C enumerator c/polyhex.c (Redelmeier, axial hex grid, 12 symmetries, holeless): identical to the Python lists for n = 6, 8, 10, 11; n = 12/13/14 give 669,584 / 3,198,256 / 15,367,577 free holeless shapes in 6 s / 33 s / 171 s. heesch-sat gen also gives 669,584 at n = 12.
- Own CNF cascade (lattice check, then hc k = 1, 2, 3 with pair holes) is > 4 s/shape on n = 12 (Python CNF build dominates) -> ~750 CPU h; dropped. heesch-sat `sat -isohedral` is 0.07–0.4 s/shape and is used as the filter only; every candidate is re-classified by census.classify.
- heesch-sat memory: `-maxlevel 6` ran out of 2.5 GB on every 20,000-shape chunk; memory also grows over a long input (5000-shape chunk > 1.5 GB, its 250-shape pieces 0.14–0.64 GB peak RSS). About 16% of 250-shape pieces still exceed 1.5 GB virtual; a failed piece passes at 4 GB (peak RSS 1.44 GB). Hence py/hsat_run.sh (pieces, 1.5 GB) + py/hsat_retry.sh (4 GB, then shape by shape at 7 GB).
- heesch-sat off-by-one (its own FIXME in heesch.h `solve`): if maxlevel = Heesch number + 1, the level loop ends at maxlevel and the shape is reported inconclusive. With -maxlevel 4 every Hh = 3 shape (all Hc = 3 shapes included) is "!", mixed with anisohedral tilers. Partial parse of n = 12 (74% of non-tilers): hc0 319,020, hc1 101,477, hc2 436, hc3 0, inconclusive 593. So candidates = all "!" shapes, re-classified by census.classify (which also proves anisohedral tilers by tori up to m = 8).
- n = 13, 14 runs (2026-12-17〜19): -maxlevel 3 pass + retry + stage 2 (-maxlevel 4 on "!" only; 4,485 / 9,272 shapes; half the 50-shape stage-2 pieces need > 4 GB, run shape by shape at 7 GB, one shape used 5 GB RSS). n = 14 level-3 pass ~24 h at 8–16 workers. 16 n = 14 shapes crash even at 7 GB; all turn out to be tilers. `ls`/`cat` with 61k piece files hit ARG_MAX -> find | xargs. hsat_confirm parse made streaming (stage-1 "!" lines are skipped since stage 2 holds them) — the dict of 15M canonical forms would have been copied into every worker.
- Results: Kaplan table 3 reproduced exactly at n = 12, 13, 14. Prereg 7: H9a/H9b/H9c supported (PREREG.md). Mechanism (exploratory): py/corona2_mech.py (features: rep, same, rim types, perimeter), py/corona3_reuse.py (how many level-2 tiles of a found 3-corona are surrounded like an inner tile) — REPORT §8.3.
