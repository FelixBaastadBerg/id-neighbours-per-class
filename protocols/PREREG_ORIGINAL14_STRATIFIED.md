# X3 — the correct original 14 networks on stratified and fixed-N designs

Protocol written 2026-09-24, before any ID estimate of the four VGG-bn networks on these designs was
computed, and before any of the stored stratified / fixed-N outcomes of the other ten networks were
read. Status labels: **pre-specified** unless marked *post hoc*.

Honesty note on what is already known (so these are not blind for every cell):
- The published uniform design (2,000 random validation images, about 2 per class) on the correct
  14 is already known to stay positive (+0.94 at n=1 to +0.39 at n=80; `oral_v83/sig/e4_bridge83.csv`,
  draws with seeds 1000+d from the V pool). The published-design cell below is therefore a
  known-outcome check of the two-factor model, not a blind prediction.
- Ten of the 14 (AlexNet, VGG-11/13/16/19, ResNet-18/34/50/101/152) are inside the 222-network
  `purity/pur_*.csv` and `mech/purK_*.csv` files. I have not printed or inspected their
  rows before writing this protocol. The four VGG-bn networks have never been run on these designs.

## Cohort and errors
ORIGINAL14 = alexnet, vgg11, vgg13, vgg16, vgg19, vgg11_bn, vgg13_bn, vgg16_bn, vgg19_bn, resnet18,
resnet34, resnet50, resnet101, resnet152 (torchvision IMAGENET1K_V1 weights).
- Features: 10 from `iclr_vision/feats_val/<name>__V.npy`; the four VGG-bn from
  `traj/v83/out/bn/<name>__V.npy` (same 50,000 validation images, aligned with `data_val/V_y.npy`).
- Outcome error: published top-5 error. For the ten, `networks.json` / `err5_all.csv`. For VGG-bn,
  read on the cluster from `get_model_weights(name).IMAGENET1K_V1.meta['_metrics']` (not typed by hand).
- Cache checks (job A, before any ID): shape (50000, D); apply each network's own last Linear layer
  (V1 weights) to the cached features and compare top-1 / top-5 with the published values.
  Known issue flagged in advance: `headcheck_bn.csv` shows VGG-bn top-1 about 2 points below
  published. Likely cause (read from `oral_v83/cluster/e4_bn.py`): `W.transforms()` (resize 256,
  crop 224) was applied to the already-cropped 224x224 `V_x` images, a 1.14x zoom, while the other
  ten were extracted from the JPEGs. Pass for the ten: own-head top-1 within 0.3 points of published.
  VGG-bn: reported as a caveat, with sensitivity analyses s2 and s3 below.

## Designs (exact reuse of `purity_intervention.py`)
one_per_class (K1000 m1, N1000), two_per_class (K500 m2, N1000), four_per_class (K250 m4, N1000),
strat_K100_m20 (N2000), K50_m20 (N1000), K200_m5 (N1000); 5 draws each, seeds
20260923 + 100*DESIGNS.index(kind) + s with DESIGNS = [one, two, four, strat_K100_m20, K50_m20,
K200_m5]. Ranks n in {1,2,3,4,5,7,10,15,20,30,40,60,80}; estimator L_n = mean log(D_(2n)/D_(n)),
dhat_n = kappa_n / L_n, computed with `metric_pilot.to_span` + `L_and_ranks` (same code path).
Published design: the five uniform 2,000-image draws `data_val/VU_idx.npy[s][VU_keep[s]]`, s=0..4,
exactly as `fourarm.py` arm A (ranks 1..100 of its NS list). For the ten networks this must
reproduce `fourarm.csv` (design=published, arm=A) to about 1e-6 relative; that is a code check.
Per network: dhat_n averaged over the 5 draws, then log.

## Class statistics (predictors)
Exactly the `centroid_read.py` definitions and draws (K=100, m=20, seeds 20260923+300+s, s=0..2):
tight = median ||x_i - mu_{y_i}|| / median centroid distance; cent_cv = sd/mean of the centroid
distances; averaged over the 3 draws. blur b = log(1 + tight^2), c = log cent_cv. For the ten, the
cluster values must match the local `mech/cen_*.csv` (a code check). Secondary: the same statistics
on the five strat_K100_m20 purity draws (agreement reported).

## Two-factor model (weights fitted without the 14)
Fit set: the 222-network cohort minus the ten overlapping names and minus the five timm aliases that
carry the same torchvision V1 weights (resnet18/34/50/101/152.tv_in1k) — 207 networks (184 for the
published design, which exists for the main+NP populations only in `fourarm.csv`).
Per (design, n): OLS  log dhat_n = a + w_b z_b + w_c z_c, with z-scores computed on the fit set.
Prediction for the 14: pred_n = a + w_b z_b + w_c z_c using the fit-set means and SDs.
Predicted correlation profile: r(pred_n, log err5) over the 14. The weights and the predicted
profile are written below (Section "Pre-registered predictions") before job B runs.

## Outcomes and statistics
Primary (Q1): on strat_K100_m20, r_n = r(log dhat_n, log err5) across the 14, n = 1..80.
- "Reversal" (point estimate) := r_1 > 0 and r_80 < 0 (n = 80 = 4m).
- "Significant reversal" := additionally one-sided permutation p < 0.05 for r_80 < 0.
- Permutation p: Monte Carlo, 200,000 random permutations of the error vector (14! is too many to
  enumerate; Monte Carlo SE <= 0.0011). Bootstrap: 10,000 resamples of networks, percentile 95% CI.
- With N=14 the one-sided 5% critical value is |r| of about 0.46. This is a bridge to the expanded
  cohorts, not a test of the mechanism.
Secondary: the same profile for K50_m20, K200_m5, four/two/one_per_class and the published design,
plotted against n/m (m = 20, 20, 5, 4, 2, 1, and 2 nominal for published).

Q2 (two-factor prediction, pass criteria):
- (a) Sign agreement between predicted and measured r at n=1 and at n=4m (n=80 for m=20, 20 for
  K200_m5, 16 -> nearest ranks 15/20 for four, 8 -> 7/10 for two, and n=80 for one_per_class and
  published) in all 7 designs: PASS if at least 12 of 14 cells agree.
- (b) Level prediction across networks: r(pred_n, measured log dhat_n) over the 14 at n=1, m, 4m
  on strat_K100_m20: PASS if >= 0.7 at n=1 and n=m (the lead reported R^2 0.86-0.95 at and below m)
  and reported without a bar at 4m (the lead reported R^2 of about 0.6 there).
- (c) Q3, published non-reversal: PASS if the fit-set weights predict r_80 > 0 for the 14 in the
  published design while giving r_80 < 0 on the fit set itself, AND the within-14 decomposition
  (r(b, err), r(c, err) among the 14) identifies which factor keeps the sign positive.

## Sensitivity analyses (pre-specified)
s1: without AlexNet (N=13; AlexNet is an error outlier at 20.9% top-5).
s2: the ten non-bn networks only (single, clean extraction path).
s3: VGG-bn errors replaced by own-head top-5 error on the cached features (and all 14 on own-head
    top-5 error), to bound the preprocessing caveat.

## Side task S (cache sanity, feats_rec_val and feats_vit_val)
For the first 3 models (sorted file names) of each directory: shape check (50000, D); 1-NN
same-class rate on (i) the strat K100 m20 draw of `centroid_read.py` (s=0; chance = 19/1999 = 0.0095)
and (ii) published-design draw 0 (compare with `fourarm.csv` hit1 for sound models of similar error).
Reference: the same rates for resnet50, resnet152 and alexnet from feats_val.
PASS if every model's stratified 1-NN rate is >= 0.3 and inside or above the range of the sound
reference models; FAIL (defective, as feats_nc2) if any is < 0.05.

## Compute budget
Job A (predictors + cache checks): < 10 min CPU. Job B (IDs, 14 nets x 35 clouds): < 20 min CPU.
Partition `test` (or `shared`), account <lab>; files under
`<local-path>`.

## Pre-registered predictions (appended 2026-09-24 19:30, after job A [predictors + cache checks only], before job B [IDs] was submitted)

Job A results used here (no ID outcome): `x3_classstats.csv` (cluster stats reproduce local `mech/cen_*.csv` for the ten exactly, max |diff| = 0; the five tv_in1k aliases have identical stats to torchvision, so excluding them was necessary), `x3_headcheck.csv` (published err5 of VGG-bn read from torchvision meta: 10.190, 9.626, 8.484, 8.158).

Predictors of the 14 (z-scores on the 207-network fit set; the VGG and VGG-bn families sit 2.9-3.5 SD above the fit-set mean in log cent_cv, i.e. the prediction is an extrapolation in c):

| model     |   tight |   cent_cv |     b |      c |     zb |    zc |   lerr |
|:----------|--------:|----------:|------:|-------:|-------:|------:|-------:|
| alexnet   |   1.283 |     0.177 | 0.973 | -1.729 |  2.725 | 2.973 |  3.041 |
| resnet101 |   0.718 |     0.102 | 0.416 | -2.281 | -0.283 | 0.837 |  1.865 |
| resnet152 |   0.695 |     0.099 | 0.394 | -2.309 | -0.399 | 0.729 |  1.784 |
| resnet18  |   0.845 |     0.128 | 0.539 | -2.056 |  0.382 | 1.708 |  2.391 |
| resnet34  |   0.81  |     0.11  | 0.504 | -2.209 |  0.194 | 1.115 |  2.149 |
| resnet50  |   0.731 |     0.11  | 0.428 | -2.203 | -0.213 | 1.137 |  1.965 |
| vgg11     |   0.891 |     0.193 | 0.584 | -1.643 |  0.626 | 3.306 |  2.431 |
| vgg11_bn  |   0.782 |     0.19  | 0.477 | -1.662 |  0.05  | 3.234 |  2.321 |
| vgg13     |   0.886 |     0.199 | 0.58  | -1.614 |  0.602 | 3.417 |  2.375 |
| vgg13_bn  |   0.771 |     0.184 | 0.467 | -1.693 | -0.008 | 3.114 |  2.264 |
| vgg16     |   0.827 |     0.2   | 0.521 | -1.607 |  0.288 | 3.446 |  2.264 |
| vgg16_bn  |   0.719 |     0.181 | 0.417 | -1.708 | -0.277 | 3.056 |  2.138 |
| vgg19     |   0.793 |     0.206 | 0.488 | -1.581 |  0.107 | 3.547 |  2.211 |
| vgg19_bn  |   0.7   |     0.175 | 0.398 | -1.741 | -0.375 | 2.927 |  2.099 |

Within the 14: r(b, log err) = +0.924, r(c, log err) = +0.564, r(b, c) = +0.309. Fit set (207): +0.701, +0.532, +0.344.

Fitted weights (fit set only) and predicted r(pred_n, log err5) over the 14, by design (columns) and rank (rows):

|   n |   K200_m5 |   K50_m20 |   four_per_class |   one_per_class |   published |   strat_K100_m20 |   two_per_class |
|----:|----------:|----------:|-----------------:|----------------:|------------:|-----------------:|----------------:|
|   1 |     0.965 |     0.827 |            0.969 |           0.966 |       0.97  |            0.833 |           0.969 |
|   2 |     0.969 |     0.907 |            0.969 |           0.688 |       0.97  |            0.911 |           0.94  |
|   3 |     0.969 |     0.947 |            0.969 |           0.12  |       0.967 |            0.95  |           0.76  |
|   4 |     0.969 |     0.962 |            0.887 |          -0.155 |     nan     |            0.963 |           0.294 |
|   5 |     0.852 |     0.968 |            0.721 |          -0.275 |       0.866 |            0.968 |           0.001 |
|   7 |     0.463 |     0.97  |            0.248 |          -0.383 |       0.441 |            0.97  |          -0.274 |
|  10 |    -0.141 |     0.97  |           -0.226 |          -0.454 |      -0.062 |            0.969 |          -0.41  |
|  15 |    -0.384 |     0.963 |           -0.423 |          -0.515 |      -0.318 |            0.967 |          -0.503 |
|  20 |    -0.482 |     0.337 |           -0.499 |          -0.554 |      -0.403 |            0.625 |          -0.553 |
|  30 |    -0.575 |    -0.24  |           -0.585 |          -0.609 |      -0.49  |            0.059 |          -0.617 |
|  40 |    -0.627 |    -0.471 |           -0.638 |          -0.65  |      -0.542 |           -0.327 |          -0.661 |
|  50 |   nan     |   nan     |          nan     |         nan     |      -0.58  |          nan     |         nan     |
|  60 |    -0.689 |    -0.619 |           -0.704 |          -0.707 |     nan     |           -0.521 |          -0.717 |
|  70 |   nan     |   nan     |          nan     |         nan     |      -0.636 |          nan     |         nan     |
|  80 |    -0.732 |    -0.694 |           -0.747 |          -0.751 |      -0.658 |           -0.601 |          -0.754 |
| 100 |   nan     |   nan     |          nan     |         nan     |      -0.693 |          nan     |         nan     |

Fit-set R^2 by design and rank:

|   n |   K200_m5 |   K50_m20 |   four_per_class |   one_per_class |   published |   strat_K100_m20 |   two_per_class |
|----:|----------:|----------:|-----------------:|----------------:|------------:|-----------------:|----------------:|
|   1 |      0.87 |      0.69 |             0.9  |            0.87 |        0.91 |             0.7  |            0.92 |
|   2 |      0.92 |      0.78 |             0.93 |            0.42 |        0.93 |             0.78 |            0.82 |
|   3 |      0.94 |      0.83 |             0.94 |            0.3  |        0.94 |             0.83 |            0.54 |
|   4 |      0.94 |      0.86 |             0.76 |            0.32 |      nan    |             0.86 |            0.35 |
|   5 |      0.73 |      0.89 |             0.58 |            0.36 |        0.75 |             0.89 |            0.33 |
|   7 |      0.46 |      0.93 |             0.39 |            0.43 |        0.45 |             0.92 |            0.38 |
|  10 |      0.39 |      0.96 |             0.41 |            0.49 |        0.33 |             0.95 |            0.46 |
|  15 |      0.46 |      0.95 |             0.49 |            0.54 |        0.38 |             0.95 |            0.53 |
|  20 |      0.52 |      0.5  |             0.53 |            0.57 |        0.42 |             0.62 |            0.57 |
|  30 |      0.58 |      0.44 |             0.57 |            0.6  |        0.48 |             0.42 |            0.6  |
|  40 |      0.6  |      0.53 |             0.59 |            0.61 |        0.52 |             0.46 |            0.61 |
|  50 |    nan    |    nan    |           nan    |          nan    |        0.54 |           nan    |          nan    |
|  60 |      0.61 |      0.59 |             0.61 |            0.61 |      nan    |             0.54 |            0.61 |
|  70 |    nan    |    nan    |           nan    |          nan    |        0.57 |           nan    |          nan    |
|  80 |      0.59 |      0.59 |             0.59 |            0.59 |        0.57 |             0.58 |            0.6  |
| 100 |    nan    |    nan    |           nan    |          nan    |        0.57 |           nan    |          nan    |

**Formal predictions (two-factor model, fitted without the 14):**
- strat_K100_m20: reversal. Predicted r_1 = +0.833, r_20 (m) = +0.625, r_40 (2m) = -0.327, r_80 (4m) = -0.601.
- Every other design also reverses: predicted r at the largest rank is -0.69 to -0.75.
- Published design: predicted r_80 = -0.658. **The measured value is already known to be positive**
  (+0.39 on the e4 draws). So the two-factor model is expected to FAIL criterion Q2(c) unless the
  published draws used here behave differently. Pre-stated: if the published cell is positive and the
  model says negative, the NC1/NC2 two-factor model does NOT explain the published non-reversal,
  and this is reported as a failure.
- My own (informal) expectation, stated for honesty: because the known published cell already
  contradicts the model, I give roughly even odds that strat_K100_m20 reverses on the 14.

