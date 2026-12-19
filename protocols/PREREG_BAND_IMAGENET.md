# Frozen: across ImageNet networks, the sign change of the ID–error relation is set by per-class sample density, and the high-rank branch aligns with spectral dimensionality

Date frozen: 2026-09-13. Frozen before any class-stratified validation
computation below.

## Exploratory basis (disclosed)

Corollary `band` says the ratio estimator at (n, 2n) reads within-class
collapse when n/m ∈ [1/2, 1) and reads the class-mean configuration when
n ≥ m.

- **Existing sweeps (post hoc).** The existing training-feature sweeps pooled
  100 classes subsampled to m ∈ {3, 10, 30, 100} (torchvision, 51 nets; timm
  replication, 72 nets). Examined post hoc (2026-09-13) against n/m, the
  Pearson r(ID_n, top-5 error) is:
  - positive up to about n ≈ m;
  - negative from the first grid rank at or above 1.5m–2m (torchvision: m=3 → 5,
    m=10 → 15, m=30 → 50; timm: m=3 → 5, m=10 → 20, m=30 → 50);
  - for m ≥ 100, still positive at the largest rank computed (100).
- **Protocol 8 validation pools.** Protocol 8 computed rank sweeps on
  validation pools with m ∈ {3, 10, 25} over 1,000 classes. Those sweeps were
  not examined against n/m and are not used here.
- **CIFAR training.** On CIFAR training trajectories (protocols 11–12), the
  compression band follows m with slope 1.04.

## Data and networks

- **Features:** the validation features already extracted for protocol 8
  (`iclr_vision/feats_val`, 50,000 images, 50 per class, float64 in
  computation).
- **Zoos:**
  - TV, 51 torchvision networks (outcome: published top-5 error);
  - TIMM, 72 timm networks (outcome: timm top-5 error);
  - R50, 16 ResNet-50 recipes, descriptive only.
- **Duplicates:** exact duplicate feature rows in the first network define a
  global exclusion mask, and later copies are dropped. Any zero off-diagonal
  neighbour distance aborts that cell, and the abort is logged.

## Designs (class-stratified, seed 20260918)

- **K1000** (all classes): m ∈ {2, 5, 20}, i.e. S = 2,000, 5,000, 20,000; 5 draws
  each.
- **K100:** a fixed random set of 100 classes (seed 20260918); m ∈ {5, 20, 50},
  i.e. S = 500, 2,000, 5,000; 5 draws each (m = 50 uses all images, 1 draw).
- **Rank grid:** G = {1, 2, 3, 4, 5, 7, 10, 14, 20, 28, 40, 56, 80, 113, 160, 226,
  320}, restricted to 2n ≤ S/4. The ratio estimator is averaged over draws.
- **Nearest grid rank:** g(x) is the grid rank nearest to x on a log scale.

## Hypotheses

Pearson r across networks, one curve per zoo × design; percentile 95%
bootstrap over networks (2,000 resamples, seed 0).

- **J1 (band reads collapse, positive).** r(ID at g(m/2), error) > 0, with a CI
  excluding 0.
  - Cells: 6 designs × 2 zoos = 12.
  - **Pass** if ≥ 11/12 cells hold.
- **J2 (above band reads class means, negative).** r(ID at g(4m), error) < 0,
  with a CI excluding 0, in every cell where g(4m) is admissible.
  - Admissible cells: K1000 m ∈ {2, 5, 20} and K100 m ∈ {5, 20}. K100 m = 50
    needs n = 226 ≤ 625, so it is also admissible. That gives 12 cells.
  - **Pass** if ≥ 11/12 cells hold.
- **J3 (density, not sample size).** n† is the smallest grid rank greater than
  g(m/2) with r < 0; n† is undefined if no such rank exists.
  - **Matched S:** K1000 m=2 vs K100 m=20 (S = 2,000), and K1000 m=5 vs K100 m=50
    (S = 5,000). n† must differ by a factor ≥ 4.
  - **Matched m:** K1000 vs K100 at m = 5 and at m = 20. n† must agree within a
    factor of 2.
  - **Pass** if ≥ 7/8 comparisons (4 per zoo) hold. An undefined n† fails its
    comparison.
- **J4 (scaling).** Per zoo, the OLS slope of log n† on log m over the 6 designs
  lies in [0.6, 1.4].
  - **Pass** if both zoos hold. Designs with undefined n† are excluded; at
    least 4 must remain.
- **J5 (reconciliation with spectral measures).** Spectral measures come from
  the covariance of all 50,000 validation features of each network:
  - RankMe (exp entropy of normalised singular values of the centred feature
    matrix);
  - effective rank (exp entropy of normalised covariance eigenvalues);
  - α-ReQ exponent α (least-squares slope of −log eigenvalue on log rank,
    ranks 1–100).

  Take the K1000 m = 2 design, with band rank g(1) = 1 and above-band rank
  g(8) = 7. Per zoo, all of the following must hold:
  - (a) r(RankMe, error) < 0;
  - (b) r(RankMe, ID at n = 7) > r(RankMe, ID at n = 1);
  - (c) r(α, ID at n = 7) < r(α, ID at n = 1).

  **Pass** if (a)–(c) hold in both zoos (6 conditions). The CI for (a) is
  reported; (b) and (c) are point comparisons, with the bootstrap probability
  that the ordering holds reported.
- **J6 (incremental value of the high-rank branch).** Per zoo, the partial
  r(ID at n = 7, error | log PR of class means) on the K1000 m = 2 design,
  with a bootstrap CI.
  - Reported as "carries information beyond class-mean PR" if the CI excludes
    0, and "reducible to class-mean PR" otherwise.
  - Both outcomes are reportable; this is not part of promotion.
- **Primary claim promoted if J1, J2 and J3 pass.** J5 decides whether the
  reconciliation sentence is kept in the paper.

## Descriptive (not gated)

- Spearman versions of all correlations.
- Per rank, partial r(ID_n, error) controlling for NC1 and for the PR of class
  means (validation, all 50,000 features).
- PR of the feature covariance, correlated with error.
- **Per-query density on the protocol 8 uniform draws (VU; 5 draws of 2,000):**
  - queries are grouped by the number of same-class points in the draw
    (1 = no other, 2, ≥ 3);
  - for each group, the per-network mean of log(D2/D1) (TwoNN moment form) is
    correlated with error.
- R50 recipe curves.

## Integrity

- Scripts are committed before running.
- Output directories are never overwritten.
- A two-network smoke run is permitted for the pipeline only; its correlations
  are not computed.
