# Pre-registration: near-duplicate depth, test 2 — depth curve at K = 1000 (dream_derivations.md §3, test 2)

Frozen: Fri Sep 25 17:19:46 BST 2026 — written before any class-means-only estimate on the K = 1000, m = 5 arm was computed by this
test, and before test 1's results were read.

## Claim under test
Above the class size the class-means-only estimate at n reads the q1-th against the q2-th nearest class mean,
q1 = ceil((n-m+1)/m), q2 = ceil((2n-m+1)/m); at n = q m, q1 = q and q2 = 2q. If each class has about s ~ 1-2
near-duplicate class means at K = 1000, the gap at q = 1 (nearest against second-nearest mean) is a block/tie
statistic with no ordering by error, and the layout (negative) signal appears only once q1 > mean q_dup, i.e. q >= 2.

## Data
- Networks: the 222 head-checked ImageNet networks (<cluster> iclr_vision caches feats_val / feats_np_val /
  feats_fam_val, *__V.npy; never feats_nc2), in the order of every paper script.
- Probe: the paper's existing K = 1000, m = 5 arm of the Appendix D design grid (Table "Every probe arm",
  n* = 12.54): mechanism_nc2/cluster_scripts/purity_grid.py, arm index 6 ("K1000_m5"), seeds 20260924 + 600 + s,
  s = 0, 1, 2 (three draws); design(): rng = default_rng(seed); cls = rng.choice(1000, 1000, replace=False);
  idx = concat over cls of rng.choice(images of class c, 5, replace=False), from the 50 validation images per class.
- Reproduction check (before use): the full estimate dhat_n at n = 5, 20, 80 recomputed on these draws must match the
  stored values in mechanism_nc2/oral/purgrid_*.csv (design K1000_m5) to relative error <= 1e-6 in every
  network x draw; the maximum deviation is reported. If they do not match, the draws are regenerated from the same
  rule and the mismatch is reported.
- Error: log top-5 error, 224-px matched, P/v77_new_work/err_audited.csv column err5_matched.
- Families: P/exp0924/X5_primary_confirmatory/lineage_map.csv, column lineage.

## Definitions
Class-means-only estimate (paper Equation 3, dhat^0_n = dhat_n({mu_{y_i}}_i), estimator of Equation 2), per draw:
mu_c = mean of the 5 probe features of class c (the probe's own class means); every probe point is replaced by its
class mean; for class a, d_a = the distances ||mu_a - mu_b|| to the 999 other means, each repeated m = 5 times and
sorted ascending (0-indexed); L0_n = (1/1000) sum_a log(d_a[2n-m] / d_a[n-m]); dhat0_n = kappa_n / L0_n,
kappa_n = psi(2n) - psi(n). (Identical to mechanism_nc2/cluster_scripts/centroid_read.py and estimators_fast.py.)
Depths q = 1, 2, 4, 8, 16, i.e. n = 5, 10, 20, 40, 80.
Per-network statistic (paper convention): x_q = log(mean over the three draws of dhat0_{q m}); y = log err5_matched.
r_q = Pearson r(x_q, y) across the 222 networks. 95% interval: family-clustered bootstrap (whole families resampled
with replacement, 2,000 resamples, default_rng(20260925), percentile 2.5/97.5; one shared set of family draws for all q).

## Criterion (from dream_derivations.md §3, test 2)
PASS iff (i) r_1 >= 0 (non-negative at q = 1), and (ii) for every q in {2, 4, 8, 16}: r_q < 0 and the 95% interval
excludes zero (upper bound < 0). Since (i) requires r_1 >= 0, q = 1 cannot be "negative with an interval excluding
zero"; so the set of depths that are negative with an interval excluding zero is exactly {q >= 2}. Otherwise FAIL.

Reported alongside (descriptive, no criterion): the interval at q = 1; r_q per draw; the full estimate's r at the same
n on the same draws; per-population r (main / NP / FAM).

All outcomes reported, pass or fail. Scripts: P/iclr_v_E10/scripts/dups_t2_*.py; outputs P/iclr_v_E10/data/dups/.
