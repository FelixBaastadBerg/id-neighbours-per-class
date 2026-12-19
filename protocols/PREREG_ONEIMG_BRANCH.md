# Pre-registration: the one-image-per-class branch as Theorem 1's second term (vE8_experiments.md item 3)

Frozen: Fri Sep 25 17:01:47 BST 2026 — written before any of the statistics (a), (b) or the equalised arm below was computed.

## Known before freezing (stated so the reader can judge the test)

- The paper's m = 1 result MCPURZERO = +0.580 is the row-level Pearson r (222 networks x 5 draws = 1,110 rows) of
  log dhat_1 with log err5 from mechanism_nc2/err5_all.csv (manifest77.py line 480). From the stored purity CSVs I
  recomputed it as +0.580 (row level, err5_all) and +0.599 (network level, mean over draws, err5_matched). No other
  quantity of this test has been computed.
- exp0924/X2 (same draws, same class means): arm D, every residual norm set to the draw median (dispersion 0 in every
  network), gave r = +0.568 [lineage CI 0.349, 0.741]; arm B (median tightness equalised) +0.354; arm BD (tightness
  and every norm equalised) +0.438. Appendix E reports that the dispersion of residual norms correlates with log error
  at -0.81 / -0.74 / -0.81 on other probes. The X2 arm D result makes a pass unlikely; the test is run as specified.

## Data

- Networks: the 222 head-checked ImageNet networks, `*__V.npy` in feats_val (139), feats_np_val (55), feats_fam_val (28)
  on the <cluster> scratch `iclr_vision`, in X2's sorted order; labels data_val/V_y.npy (50 validation images per class).
  feats_nc2 is not used.
- Design: the one-per-class arm, K = 1000, m = 1, N = 1000, the same 5 probe draws as the paper and X2:
  `design('one_per_class', 20260923 + s)`, s = 0..4, identical RNG call sequence to purity_intervention.py / x2_blur.py.
- Class means: mu(c) = mean of the 49 validation images of class c not in the draw (X2's mu_pop). Residual
  r_i = x_i - mu(y_i), in the network's ambient feature space.
- Estimator path as X2: to_span isometry, squared distances floored at 1e-30, L_1 = 0.5 mean_i log(D2_i,(2)/D2_i,(1)),
  dhat_1 = (psi(2) - psi(1)) / L_1.
- Error: log top-5 error, 224-px matched (v77_new_work/err_audited.csv, err5_matched). Lineages for the secondary
  interval: oral_v79/continuation/family_map.csv, fam_broad.
- Network-level value of any per-draw quantity: mean over the 5 draws (for dhat: mean of log dhat_1).

## Checks (before any statistic below is looked at)

- Head check: for every network, 1-NN same-class rate on the uniform 2,000-image subset (seed 20260924; chance about
  0.001) must exceed 0.05, with median above 0.3; also nearest-class-mean accuracy in draw 0. Values are compared with
  X2 sanity.csv (same subset).
- M1: L_1 of the original cloud must reproduce the stored purity CSV (mechanism_nc2/purity/pur_*.csv) for every
  (network, draw) to |relative difference| < 1e-6.
- Reproduction: from the features, the row-level r(log dhat_1, log err5_all) must be within +-0.03 of +0.580. If not,
  stop and report. The network-level r with err5_matched is also reported.
- M-a (Theorem 1 check): per (network, draw), the finite-difference response (L_1(t) - L_1(1)) / log(1/t) at
  t = 0.999 of the contracted cloud x_i(t) = mu(y_i) + t r_i must agree with statistic (a): Pearson r over the
  1,110 network-draws >= 0.99. If below 0.95, stop and diagnose.

## Statistics

(a) Foreign-pair response. With one image per class every neighbour is in another class, so the occupancy term is zero
and Theorem 1 gives dL_1/dlog(1/t) at t = 1 as sum_j w_j pibar_j with w_1 = -1, w_2 = +1:
  S_a = pibar_2 - pibar_1,  pibar_j = (1/N) sum_i pi_{i,i(j)},
  pi_{ik} = <x_i - x_k, mu(y_i) - mu(y_k)> / ||x_i - x_k||^2,
with i(j) the j-th nearest neighbour of query i in the estimator's ordering. pibar_1 and pibar_2 are reported too.

(b) Dispersion of residual norms: disp = (Q75 - Q25) / Q50 of ||r_i|| across the 1,000 probe images of a draw
(numpy percentile, linear interpolation).

Correlations: Pearson r across the 222 networks of the network-level S_a and disp with log err5_matched and with the
network-level log dhat_1 of the original cloud. Intervals: 95% percentile bootstrap over networks, 2,000 resamples,
seed 20260925; lineage bootstrap reported as secondary. Spearman reported as secondary.

## Intervention (primary arm F)

- Common value c* = median over the 222 networks of the network-level disp.
- Per draw: rho_i = ||r_i||, M = median_i rho_i (np.median), u_i = rho_i / M. Solve for gamma > 0 (Brent on
  [1e-3, 50], tolerance 1e-12) such that IQR(u^gamma) / median(u^gamma) = c*. New norms
  rho'_i = M u_i^gamma / median_j(u_j^gamma); r'_i = r_i rho'_i / rho_i; x'_i = mu(y_i) + r'_i.
  This is a power stretch of the norm distribution about its median in log space: every residual direction and the
  rank order of the norms are kept, the median norm is M exactly, the dispersion is c* exactly, class means untouched.
- Recompute dhat_1 on x' by the same estimator path; network level = mean over draws of log dhat_1.
- Manipulation checks: |disp(x') - c*| < 1e-8 in every draw, |median rho' / M - 1| < 1e-10, all cos(r'_i, r_i) = 1.

## Criterion

PASS iff after equalisation r(log dhat_1, log err5_matched) <= +0.20 across the 222 networks (point estimate; the same
bar as the failed tightness intervention X2 P1). Otherwise FAIL. Reported either way, with the 95% network-bootstrap
interval.

## Secondary (descriptive, no bar)

- F25 / F75: arm F with the target at the 25th / 75th percentile of network-level disp.
- F_aff: affine stretch rho'_i = M + (c*/disp) (rho_i - M) (median and dispersion exact); draws where any rho'_i <= 0
  are excluded and counted.
- S_a recomputed on the arm-F cloud and its r with log error; r of arm-F log dhat_1 with original log dhat_1 and with
  disp; lineage-bootstrap interval for the primary.

## Outputs

Scripts iclr_v_E9/scripts/oneimg_*.py; data iclr_v_E9/data/oneimg/; macros iclr_v_E9/numbers/vE9_oneimg.tex (prefix
OI). No .tex file of the paper is edited.
