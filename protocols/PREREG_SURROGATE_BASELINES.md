# Frozen: baselines and hierarchy for the geometry surrogate; reversal with MLE-ID (protocol 42)

Date frozen: 2026-09-15. Frozen before computation. Asked for by v14 review B
(weaknesses 2 and 7).

**Populations, designs, draws, targets.** As in protocol 40: 7 populations,
primary designs (ImageNet K100_m20; CIFAR m = 20), target log error. Real and
S_geo curves are taken from protocol 40 (`surrogate_compute_v1/sweeps.csv`).

## New surrogates (same construction and seeding scheme as protocol 40)

- **S_mean:** x_i = μ_{y_i} + s̄ · g_i/‖g_i‖. Class means plus one global radius
  (the median centroid distance) with isotropic directions.
- **S_cls:** x_i = μ_{y_i} + s_{y_i} · g_i/‖g_i‖, with class-median radii.
- S_iso (per-point real radii, isotropic) and S_geo are taken from protocol 40.

This gives the hierarchy S_mean ⊂ S_cls ⊂ S_iso ⊂ S_geo.

## Baselines for curve agreement

- **B_pop:** for each population, the mean of the real r(n/m) curves of the other
  six populations. It is linearly interpolated in log(n/m) on the target
  population's grid, over ranks both cover.
- **B_shuf:** the S_geo ID rows permuted across networks within the population
  (1,000 permutations, seed 0); mean RMSE over permutations.

## Agreement metrics (per population, over the primary grid)

- RMSE between real and predicted r(n) curves, in r units.
- Pearson correlation of the curves.

## Hypotheses

- **J1 (primary).** RMSE(S_geo) < RMSE(B_pop) in ≥ 6/7 populations.
- **J2 (primary).** RMSE(S_geo) < RMSE(B_shuf) in ≥ 6/7 populations.
- **J3.** RMSE(S_geo) ≤ RMSE(S_mean) in ≥ 6/7 populations: per-point geometry
  matters.
- **Descriptive.** The full hierarchy of RMSEs and correlations.

## MLE-ID reversal (ImageNet, TV and TIMM, designs K100_m20 and K1000_m2)

- **Estimator:** moment-pooled Levina–Bickel,
  d̂_k = 1 / mean_i[(1/(k−1)) Σ_{j<k} log(D_k/D_j)], at k ∈ {2, 3, 4, 5, 7, 10,
  14, 20, 28, 40, 56, 80, 113, 160, 226} with k ≤ S/4. Real features, protocol 13
  draws.
- **M1.** In ≥ 3/4 cells, r(d̂_k, log err) ≥ +0.5 at some k ≤ max(2, m) and
  ≤ −0.3 at some k ≥ 4m.
