# Frozen: held-out validation images, generalisation to robustness outcomes, and a within-architecture recipe zoo

Date frozen: 2026-09-13, after all outcomes of protocols 1–7
(`PREREG_MECHANISM.md` included) were known, and before any computation below.
Motivated by a blind review:

- the training-image features may make the NC1 reduction non-transferable;
- "ID adds nothing" is an underpowered null;
- results rest on one relation;
- architecture is confounded with training.

## Data

- **Images:** ImageNet-1k validation, all 50,000 images (50 per class), with the
  standard eval crop. Five uniform draws of 2,000 images (seed 20260915) form
  the "published-type" samples VU. Exact pixel duplicates within a draw are
  removed.
- **Networks:**
  - **TV:** the 51 torchvision networks.
  - **TIMM:** the 72 timm networks of protocol 6.
  - **R50:** every timm `resnet50.*` model with a tag ending `in1k`, no
    extra-data tokens (the protocol-6 exclusion list), and a results row at
    `img_size` 224. Sixteen expected.
- **Outcomes:**
  - top-5 error (published torchvision metadata for TV; timm
    `results-imagenet.csv` at 224 for TIMM and R50);
  - for TIMM and R50 only, top-1 error on ImageNet-R, ImageNet-Sketch,
    ImageNetV2 (matched frequency) and ImageNet-A, from the timm results
    tables downloaded 2026-09-13 (rows at 224).

## Measurements (all on validation features)

- **ID sweep:** the ratio estimator at ranks n in
  {1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 70, 100} on each VU draw, averaged over
  draws.
- **Baselines on all 50,000 validation images (K = 1000 classes):**
  - NC1 = tr(Sigma_W Sigma_B^+)/K;
  - PR of class means;
  - median within-class PR (50 points per class);
  - log u;
  - NC2 equinorm = CV of ||mu_c − mubar||;
  - NC2 equiangularity = SD of pairwise cosines of the centred, normalised
    class means;
  - ETF deviation = mean |cos + 1/(K−1)|.
- Within-class statistics use the pooled within-class covariance.

## Predictions and decision rules

Pearson correlations, with Spearman reported. Scan correction as in protocol 7
(10,000 permutations, maximum |r| over the 12 ranks).

**V1 (held-out replication of the sign reversal).** In TV and in TIMM
separately, on validation features:
- n = 1 has r > 0.5;
- some rank n ≥ 10 has r < 0;
- both signs pass the scan-corrected threshold.

The reversal **replicates on held-out images** if V1 holds in both zoos.

**V2 (held-out mechanism).** In both zoos:
- r(ID at n = 1, NC1) > 0.7;
- r(ID at n = 50, PR of class means) > 0.5.

**V3 (reducibility with an equivalence bound; pooled 123 networks).**
- **Families:** protocol-5 prefixes for TV; each TIMM network is its own
  family.
- **Nested leave-one-family-out prediction of top-5 error:**
  - base model: linear regression on standardised NC1, PR of class means,
    within-class PR, log u, NC2 equinorm and NC2 equiangularity, plus a zoo
    indicator;
  - full model: base plus ID at n = 1 and ID at n = 50.
- ΔR² = R²_full − R²_base, with a 95% family-bootstrap interval
  (2,000 resamples).
- **REDUCIBLE:** the upper bound < 0.05.
- **ADDS:** the lower bound > 0.
- Otherwise **INDETERMINATE**.
- The same is reported with Spearman-rank-transformed variables.

**V4 (generalisation to robustness outcomes; TIMM).** For each of the four
robustness errors:
- report r at n = 1 and n = 50;
- apply the scan-corrected sign test;
- compute the partial r of ID (n = 1, n = 50) given the six baselines.

The reversal **generalises** if both signs pass the scan-corrected threshold
for at least three of four datasets. The reduction generalises if every
partial-r interval (5,000 network bootstraps) includes 0 for at least three of
four datasets.

**V5 (within-architecture recipe zoo; R50, descriptive with intervals).**
- r(ID at n = 1, top-5 error), r(ID at n = 50, top-5 error), r(ID at n = 1, NC1)
  and r(ID at n = 50, PR of class means), each with a 95% bootstrap interval.
- **Directional prediction:** r at n = 1 exceeds r at n = 50, with the paired
  bootstrap interval of the difference excluding 0.
- Because n ≈ 16 and top-5 error spans about 2.5 points, no other promotion is
  declared.

## Integrity

New output directories. All networks, draws and failures are retained.
Networks that fail to load are listed and excluded before outcomes.

## Additional analyses (frozen in the same commit, before computation)

These were added after a second blind review, which asked for discriminating
controls and a coupling between theory and the case study.

**V6 (surrogate ablations; TV and TIMM on validation features).** Each draw is
replaced by one of four surrogates, keeping labels and class counts:

- **S_full:** real class means plus the pooled within-class covariance (as in
  protocol 7).
- **S_iso:** real class means plus an isotropic within-class covariance with
  matched trace. This breaks the within-class spectrum.
- **S_means_iso:** class-mean offsets re-drawn in isotropic random directions,
  with norms kept, plus the pooled within-class covariance. This changes the
  class-mean participation ratio.
- **S_both:** both changes.

For each surrogate we report r(ID, error) at n = 1 and n = 50 with network
bootstrap intervals, and the scan-corrected sign test. This analysis is
descriptive, with one directional prediction: S_full shows both signs, and at
least one of S_iso or S_means_iso loses the negative high-rank relation (its
n = 50 interval includes or exceeds 0).

**V7 (label-free radius normalisation).**
- **Pooled validation clouds** at m in {3, 10, 25} images per class over all
  1,000 classes, plus the VU draws, with the rank sweep.
- **Radius** is expressed in units of the class radius (as before) and of a
  label-free median pairwise distance in the same cloud.
- **Collapse metric:** as in protocol 7, M3.
- The label-free normalisation **preserves collapse** if its residual SD is at
  most 1.5 times the class-radius version, in both zoos.

**V8 (family robustness of the reversal; TV).**
- 2,000-resample family bootstraps of r at n = 1 and n = 50, on training (U)
  and validation (VU) features.
- The reversal is **family-robust** if the n = 1 interval lies above 0 and the
  n = 50 interval below 0, on both feature sets.

**V9 (where the sign changes; link to support composition).**
- For each network and rank n, the fraction of VU queries whose ranks n..2n
  are all cross-class.
- n* for a zoo is the smallest n at which the median of this fraction over
  networks exceeds 0.9.
- **Prediction:** the largest n with positive r lies in [n*/2, 2n*], and so
  does the smallest n with negative r, in both zoos.
- Also reported: per network, the fraction of VU queries whose rank-1
  neighbour is same-class, and the partial correlation of ID at n = 1 with NC1
  given that fraction.
