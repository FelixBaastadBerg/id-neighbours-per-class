# Frozen: terminal-phase compression is a band of neighbour ranks set by per-class sample density

Date frozen: 2026-09-13. Frozen after the PREREG_TRAJECTORY results (T1 not
promoted, 5/10) and before any network below was trained.

## Exploratory basis (PREREG_TRAJECTORY data, seeds 0–4, CIFAR-100, not re-used)

PREREG_TRAJECTORY's primary test failed because ID does not change
monotonically over epochs. Every support rises early in training. A decline
appears only in the terminal phase (epochs 48→100), the same window in which
NC1 falls most steeply.

We define the terminal change as Δ(n) = log ID(e100) − log ID(e48), computed on
penultimate features. It is negative only inside a band of ranks, and outside
that band it is positive:

| arch | sample (m per class) | ranks with Δ < 0 in 5/5 runs | most negative rank |
|---|---|---|---|
| ResNet-18 | S200 (m ≈ 2) | 1–3 | 2 |
| ResNet-18 | S2000 (m ≈ 20) | 1–30 | 10 |
| VGG-11 | S200 (m ≈ 2) | 1–2 | 2 |
| VGG-11 | S2000 (m ≈ 20) | 5–20 | 10 |

Increasing per-class density 10× moves the band about 10× in rank. Our reading
is as follows:
- when the (n, 2n) ratio estimator has its n-th neighbour inside the class and
  its 2n-th neighbour outside, collapse widens the gap between the two
  distances, and ID falls;
- when both neighbours lie outside the class, the estimator reads the
  class-mean configuration, which keeps expanding.

The hypothesis is that rank relative to per-class density, n/m, sets the sign.
Total sample size does not.

## Training (new runs)

- Same recipe and code as PREREG_TRAJECTORY (`train_cifar.py`). The only
  change is an env var `DATASET` that selects CIFAR-10 (10 classes, its own
  normalisation statistics).
- Datasets: CIFAR-100 and CIFAR-10.
- Architectures: ResNet-18 and VGG-11-BN.
- Seeds: 5–9 (new).
- 20 runs in total.
- Checkpoints: as before.

## Measurement

- Features: penultimate (input to the final linear layer), CIFAR test set.
- Samples are class-stratified, so per-class density m is exact. Five draws per
  design, seed 20260917:
  - CIFAR-100: m ∈ {2, 5, 20, 50} (S = 200, 500, 2000, 5000);
  - CIFAR-10: m ∈ {5, 20, 50, 200} (S = 50, 200, 500, 2000).
- Rank grid G = {1, 2, 3, 4, 5, 7, 10, 14, 20, 28, 40, 56, 80, 113, 160, 226,
  320}, restricted to 2n ≤ S − 1.
- Ratio ID at (n, 2n), averaged over draws (same estimator as before).
- Terminal change Δ(n) = log ID(e100) − log ID(e48) per run.
- Also recorded at every checkpoint: NC1, PR of class means, test error.
- g(x) denotes the grid rank nearest to x on a log scale.

## Hypotheses (a cell is dataset × arch × m; runs are units, 5 per arch × dataset)

- **H1 (compression band).** For m ≥ 5, Δ(g(m/2)) < 0 in ≥ 4/5 runs.
  - Cells: CIFAR-100 m ∈ {5, 20, 50} and CIFAR-10 m ∈ {5, 20, 50, 200}, per
    arch (14 cells).
  - **Pass** if ≥ 12/14 cells hold.
- **H2 (expansion beyond the band).** For CIFAR-100 cells m ∈ {2, 5, 20, 50},
  per arch (8 cells), Δ(g(4m)) > 0 in ≥ 4/5 runs.
  - **Pass** if ≥ 7/8 cells hold.
  - CIFAR-10 is excluded: at K = 10, rank 4m means 2n = 0.8S, which falls in
    the saturation edge described below.
- **H3 (density, not sample size).** n_min is the grid rank minimising the
  run-averaged Δ(n), per arch. The search is restricted to ranks with
  2n ≤ S/4 (see the saturation edge below).
  - **Matched density:** CIFAR-100 S2000 vs CIFAR-10 S200 (m = 20), and
    CIFAR-100 S5000 vs CIFAR-10 S500 (m = 50). n_min must agree within a
    factor of 2.
  - **Matched sample size:** CIFAR-100 S500 (m = 5) vs CIFAR-10 S500 (m = 50),
    and CIFAR-100 S2000 (m = 20) vs CIFAR-10 S2000 (m = 200). n_min must
    differ by a factor ≥ 4.
  - **Pass** if all 8 comparisons (4 per arch) hold.
- **H4 (scaling).** OLS slope of log n_min on log m, across the 14 m ≥ 5 cells
  plus CIFAR-100 m = 2 (16 cells), lies in [0.6, 1.4].
  - A cell-bootstrap (over runs) 95% CI is reported.
- **Primary claim promoted if H1 and H3 pass.**
- **Descriptive:**
  - full Δ(n) curves;
  - the timing of the dip relative to the NC1 decline;
  - per-epoch trajectories;
  - the uniform-draw variant, for comparison with the exploratory data.

## Pre-freeze smoke test disclosure

A 2-epoch CIFAR-10 VGG-11 smoke run (seed 0, not used in any test) confirmed
that the pipeline runs. It also showed that ratio ID drops sharply at the
largest admissible ranks (2n close to S), a finite-sample saturation edge. On
that basis, and before freezing:
- the n_min search is restricted to 2n ≤ S/4;
- H2 is restricted to CIFAR-100.

No Δ values were computed from the smoke run.

## Integrity

- Scripts are committed before training.
- All runs, and any failures, are reported.
- Output directories are never overwritten.
- Exploratory seeds 0–4 are not pooled into the tests.
