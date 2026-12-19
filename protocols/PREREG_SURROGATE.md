# Frozen: a parameter-free class-geometry surrogate predicts the across-network ID–error curve in seven populations (protocol 40)

Date frozen: 2026-09-15. Frozen before any computation below. Asked for by v13
review A (item 1: predict the curve, its sign and its zero-crossing from class
geometry alone; item 2: intervene on the SSL spectrum carrier).

## Surrogates (per network, built from all evaluation features)

Class means μ_c, residuals r_i, and pooled within-class covariance Σ_W with
Cholesky factor L. g_i ~ N(0, I), seeded per network.

- **S_geo** (geometry surrogate): x_i = μ_{y_i} + ‖r_i‖ · L g_i / ‖L g_i‖.
  - Keeps class means, every point's real distance to its centroid, and the
    pooled spectrum for directions.
  - Drops all real neighbourhood and direction structure.
- **S_iso** (spectrum removed): x_i = μ_{y_i} + ‖r_i‖ · g_i / ‖g_i‖, i.e.
  isotropic directions with real norms.
- **S_cov** (norms removed): x_i = μ_{y_i} + L g_i, i.e. Gaussian residuals with
  the pooled covariance.

## Populations and designs

- **ImageNet validation features** (protocol 13 draws). Networks: TV (51),
  TIMM (72), R50 (16 recipes). Designs K100_m20 (primary) and K1000_m2.
- **CIFAR-100 test features** (protocol 38 draws, seed 20261005). Designs m = 20
  (primary) and m = 5.
  - **SSL** (36) and **TR** (72): features from protocol 38.
  - **CZ** (66): epoch-100 networks of protocol 32, re-extracted.
  - **CK** (366): checkpoints of protocol 39.

**Target.** Log error for all populations: top-5 error for ImageNet, probe or
test error for CIFAR.

## Outcomes

- For each population, design and kind (real, S_geo, S_iso, S_cov), the curve
  r_kind(n) = r(ID_n, log err) over admissible grid ranks.
- **Reversal status** (per curve): some n > g(m/2) with r < −0.2 and a
  network-bootstrap (2,000 resamples, seed 0) upper bound < 0.
- **n†:** the smallest grid rank > g(m/2) with r < 0.

## Hypotheses (7 populations, primary design)

- **H1 (primary).** Reversal status of S_geo matches real in ≥ 6/7 populations.
- **H2 (primary).** Pearson correlation across ranks between r_geo(n) and
  r_real(n) is ≥ 0.8 in ≥ 6/7 populations.
- **H3.** Where both curves have n†, they agree within a factor of 2 in ≥ 80%
  of populations.
- **H4 (carrier decomposition).** ρ = r_kind / r_real at the real minimum rank
  above the band.
  - **H4a.** In TV and TIMM, ρ(S_iso) ≥ 0.7: norms carry, the spectrum is not
    needed.
  - **H4b.** In SSL, ρ(S_iso) ≤ 0.3 and ρ(S_cov) ≥ 0.7: the spectrum carries,
    norms are not needed.
- **Secondary.** H1 and H2 on the secondary designs.

## Additions from v13 review B (frozen at the same time)

- **T_nperm placebo (ImageNet TV and TIMM, both designs).** Residual norms are
  permuted at random across all points of a network; directions and means are
  kept.
  - The global norm distribution, and so v, is unchanged, but each point moves
    at least as far in log-norm as under T_glob.
  - **H5.** ρ(T_nperm) ≥ 0.7 in ≥ 3/4 cells, where T_glob gave ≤ 0.3.
- **Estimator degeneracy check (descriptive).** For real, T_glob and T_nperm:
  mean and across-network SD of ID at the real minimum rank.
- **CK stratified by epoch.** Each epoch (16, 24, 32, 48, 64, 80; about 61
  networks) is treated as its own population.
  - **H6.** S_geo reversal status matches real in ≥ 5/6 epochs; curve
    correlation ≥ 0.8 in ≥ 5/6.
  - The pooled CK population stays in H1 and H2 for comparability.
- **Spectral statistics (descriptive, every network).**
  - Participation ratio of the pooled covariance of evaluation features.
  - α-ReQ, the log-log slope of the top-100 eigenvalues of the global
    covariance.
  - NC1 and v.
  - Report r(ID at the real minimum rank, statistic) per population.
