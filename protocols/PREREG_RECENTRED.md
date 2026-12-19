# Frozen: all distances to the centre equal, with class means re-fixed by re-centring (T1.1)

Date frozen: 2026-09-25 00:11 BST (23:11 UTC, 2026-09-24). Written before any
computation for this protocol; no T_glob_rc value has been seen.

**Motivation.** In protocol 37, T_glob (every residual norm set to s̄,
directions kept, class means = fixed anchors) removed the negative branch:
ρ = +0.14, +0.04 (TV) and −0.54, −0.68 (TIMM). Protocol 68 showed that
equalising radii point by point moves each class's empirical mean away from its
anchor by a median 9–11% of the distance to the nearest other anchor, so part
of the T_glob effect may act through the class means. This protocol removes
that channel by translating points back so that class means equal the anchors
exactly.

**Data and cells (as protocols 35 and 37).** ImageNet validation features from
the cache the protocol 35/37 job scripts read (`iclr_vision/feats_val`, labels
`iclr_vision/data_val/V_y.npy`); TV (51) and TIMM (72) networks; protocol 13
draws (seed 20260918) for designs K1000_m2 and K100_m20, 5 draws each (4 cells
= zoo × design). Anchors μ_c are class means over all 50,000 validation images
(as in the protocol 37 code). ID estimator, rank grid (2n ≤ S/4) and draw
averaging as in `scaleint_compute.py`. Errors as in `plot_interventions.py`:
TV `published_err5` (`networks.json`), TIMM `top5_err` (`rep_selection.json`).
The feature cache `feats_nc2` is not used.

## Conditions

- **real:** no intervention.
- **T_glob (reproduction):** x_i = μ_c + s̄ u_i, as in protocol 37.
- **T_glob_rc (primary, the variant):** T_glob, then within each probe draw each
  class's probe points are translated by one common vector so that the class's
  empirical probe mean equals its anchor μ_c:
  x_i ← x_i − (mean_{j in probe, class c} x_j − μ_c).
- **T_glob_rcF (secondary):** T_glob, then each class's points are translated by
  one common vector so that the empirical mean over all validation images of the
  class equals μ_c (x_i ← x_i − s̄ ū_c, ū_c = class mean of u_i); probe draws are
  then taken from these points. Here the class mean is fixed at the level at
  which the anchors are defined; probe means keep their ordinary sampling
  scatter.
- **real_rc (descriptive control, no criterion):** real features with the same
  per-draw probe re-centring as T_glob_rc, to show what probe-level re-centring
  alone does.

## Outcome

Per cell, r_T(n) is the Pearson correlation across networks between the
draw-averaged ID_n under condition T and top-5 error. n* is the rank where the
REAL curve is most negative; φ = r_T(n*) / r_real(n*) (the ρ of protocols 35/37).

## Criterion (primary)

**The negative branch is removed (φ ≤ 0.2) in at least 3 of 4 cells under
T_glob_rc, with class means fixed exactly by re-centring.** The same criterion
is applied, separately and as a secondary result, to T_glob_rcF. The outcome is
reported either way.

## Sanity gate (run in the same job, before interpreting)

- The real curves must equal those in `scaleint_compute_v1/scaleint.csv`
  (per-network ID to rtol 1e-6), and the first network's real ID must match the
  protocol 13 sweeps, as in the original script.
- The reproduced T_glob φ must be within 0.02 of +0.14, +0.04, −0.54, −0.68.
  If it is not, the T_glob_rc result is reported as not interpretable.

## Diagnostics reported (descriptive)

- Displacement of class means from anchors, in units of the distance from μ_c
  to the nearest other anchor (all 1000 anchors), median over classes, then
  median over networks per zoo × design: (i) full-class mean under T_glob
  (the protocol 68 quantity); (ii) probe mean under real features and under
  T_glob (before re-centring); (iii) the same after re-centring (should be ~0).
- Spread of distances to the anchor after re-centring: within-class CV of
  ||x_i − μ_c|| over the probe points, median over classes, mean over draws,
  median over networks; also the between-class CV of the class-mean radius.
- Full correlation curves (real, T_glob, T_glob_rc, T_glob_rcF, real_rc) per cell.
