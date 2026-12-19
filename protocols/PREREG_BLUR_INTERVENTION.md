# X2 — m=1 blur intervention (open problem E17)

Written 2026-09-24 BEFORE any outcome of this experiment was computed. Everything below is
pre-specified unless marked "post hoc" in RESULT.md.

## Question

In the one_per_class design (K=1000 classes, m=1 image per class, N=1000) no query has a classmate,
yet across 222 ImageNet networks r(log dhat_1, log top-5 err) = +0.583 (purity CSVs, mean of
log dhat over 5 draws). The post hoc lead says this positive branch is carried by residual blur
(NC1-type tightness): D_ij^2 ~ Delta_ij^2 + rho_i^2 + rho_j^2, so a larger residual radius relative
to centroid spacing compresses log(D_(2n)/D_(n)) and raises dhat. A partial correlation cannot
settle this; a design intervention on the representation can. X2 edits each network's own
drawn cloud so that one factor is equalised across networks and asks whether the correlation with
error survives.

## Data and draws (identical to purity_intervention.py)

- Networks: all `*__V.npy` in feats_val (pop main, 139), feats_np_val (NP, 55), feats_fam_val (FAM, 28)
  = 222, in the same sorted order. Labels data_val/V_y.npy (50 validation images per class).
  feats_nc2 is NOT used.
- Designs and seeds exactly as purity_intervention.py `design(kind, 20260923 + 100*DESIGNS.index(kind) + s)`,
  s = 0..4, DESIGNS=[one_per_class, two_per_class, four_per_class, strat_K100_m20, K50_m20, K200_m5]:
  one_per_class (primary), two_per_class (secondary, the published regime), strat_K100_m20 (secondary;
  dropped first if compute runs long).
- Ranks n in {1,2,3,4,5,7,10,15,20,30,40,80} with 2n <= N-1.
- Estimator path: `to_span` (exact isometry, SVD) then the L_n of `L_and_ranks`
  (L_n = 0.5 * mean_i log(D2_i,(2n) / D2_i,(n)), D2 floored at 1e-30), dhat_n = (psi(2n)-psi(n))/L_n.
  For speed the sorted distance rows are computed once per cloud and all ranks read off; this gives the
  same multiset of order statistics as `L_and_ranks`. Manipulation check M1 below verifies equality.

## Population means, residuals, tightness

- For a draw, class c's population mean mu_pop(c) = mean of the validation images of class c that are
  NOT in the draw (49 for m=1, 48 for m=2, 30 for m=20). Residual r_i = x_i - mu_pop(y_i).
- tau (primary, median version) for one (network, design, draw):
  tau = median_i ||r_i|| / median_{c<c'} ||mu_pop(c) - mu_pop(c')||, the pair median over the drawn classes.
- tau_E (energy version) = sqrt( mean_i ||r_i||^2 / mean_{c<c'} ||mu_pop(c) - mu_pop(c')||^2 ).
- tau_net = mean over the 5 one_per_class draws of tau. tau* = median over the 222 networks of tau_net.
  The same tau* is used for every design (a single common target).

## Arms (built in the network's own ambient feature space, then the same estimator path)

- A original: x_i
- B tightness-equalised: mu_pop(y_i) + (tau*/tau_draw) r_i, where tau_draw is that draw's tau, so every
  cloud in B has exactly tau = tau*. Centroids, residual directions and relative residual norms kept.
- C centroid-only: mu_pop(y_i) (for m>1 each class mean repeated m times; with duplicates at distance 0
  only n >= m is defined, n < m is reported as NaN).
- D radius-equalised: mu_pop(y_i) + r_i * (median_j ||r_j|| / ||r_i||) (all residual norms set to the
  draw's median; tau unchanged; removes radial dispersion only).
- Sensitivity (pre-specified, secondary): B25 and B75 = arm B with the target set to the 25th and 75th
  percentile of tau_net over the 222 networks (one_per_class and two_per_class only).

Implementation is two-stage because tau* needs every network: stage 1 computes A, C, D and tau/tau_E
for every (network, design, draw); stage 2 computes B (and B25/B75) with tau* fixed from stage 1.

## Sanity checks (cache)

- S1: for every network, 1-NN same-class rate on a fixed uniform 2000-image subset (seed 20260924) of the
  50000 validation images; chance is about 0.001 (1000 classes). Pass if > 0.1 for every network
  (and >> 0.001). Also nearest-population-mean accuracy in one_per_class draw 0 (NCM top-1, 1000-way,
  chance 0.001), which should be well above chance and correlate negatively with log err5.
- M1 (manipulation check): arm A L_n must reproduce the stored purity CSV L_n
  (mechanism_nc2/purity/pur_*.csv) for the same model/design/draw/n to |relative diff| < 1e-6.
  If this fails, the draws are not the same and the experiment stops for diagnosis.
- M2: arm B clouds have tau = tau* exactly (by construction; checked), arm D clouds have median
  ||r|| unchanged.

## Outcome and analysis

- Per network, design, arm, rank: x = mean over draws of log dhat_n; y = log err5 (mechanism_nc2/err5_all.csv).
- r = Pearson r across the 222 networks (network weights).
- CIs: lineage bootstrap (resample fam_broad lineages from oral_v79/continuation/family_map.csv with
  replacement, 2000 reps, percentile 95%), and paired-difference CIs for r_A - r_B etc. on the same resample.
- Also: r(log dhat_1 A, log dhat_1 C) across networks (what the population centroid-only cloud reads at m=1);
  r(log dhat_1 A, blur) with blur = log(1 + tau_net^2); r(log dhat_1 C, log err5).

## Predictions (one_per_class, rank 1; primary)

- P0: r_A(1) reproduces about +0.58 (it is the same cloud as the purity CSV).
- P1 (primary, blur hypothesis): r_B(1) <= +0.20 (or negative), AND the paired lineage-bootstrap 95% CI of
  r_A(1) - r_B(1) excludes 0. PASS iff both hold.
- P2: r_C(1) < 0 (point estimate). Strong pass if the lineage-bootstrap CI upper bound < 0.
- P3: r_D(1) > 0 with lineage CI lower bound > 0 (radial dispersion is not the carrier).
  Secondary: |r_D(1) - r_A(1)| < 0.2.
- P4 (secondary, less certain): the B effect is a low-rank effect: |r_A(n) - r_B(n)| at n = 80 is
  smaller than at n = 1.
- P5 (sensitivity): B25 and B75 both give r(1) <= +0.20 if P1 passes (target-independence).

## Secondary designs

- two_per_class (published regime, m=2): report all arms. Expectation from the same hypothesis:
  r_B(1) drops relative to r_A(1) (rank 1 is below m, where the lead says blur dominates) but shell
  purity may leave a positive residue (classmates exist), so no pass bar is set; C is defined for n >= 2.
- strat_K100_m20: report all arms; expectation r_B drops below m (n < 20) and B ~ A above 4m;
  C defined for n >= 20 and should reproduce the negative above-m branch.

## Budget rule

60 min compute. If stage 1 is projected to exceed it: drop strat_K100_m20 first, then reduce to 3 draws.
Any such reduction is reported.

## ADDENDUM (post hoc, written after seeing the stage-1/2 outcomes, before running X2b)

Seen so far: in one_per_class, arm C (population centroids only) is POSITIVE at rank 1 (r = +0.27),
contrary to P2, and arm B keeps r = +0.35 at rank 1. The population means are estimates from 49
images, so they carry their own blur: E||mu_hat_a - mu_hat_b||^2 = ||mu_a - mu_b||^2 + trS_a/k_a + trS_b/k_b.
X2b (post hoc, one_per_class, same 5 draws, same ranks) asks whether C's rank-1 positivity is this
estimation blur:
- C_k: centroid-only cloud with population means from a random k of the 49 non-drawn images,
  k in {10, 25} (subset seed 20260925 + draw), plus k = 49 (= arm C, must reproduce it).
- C_deb: debiased squared distances D2_ab = ||mu_hat_a - mu_hat_b||^2 - v_a - v_b with
  v_a = sum_x ||x - mu_hat_a||^2 / ((k_a - 1) k_a) over the 49 non-drawn images (unbiased for trS_a/k_a);
  L_n from the sorted rows of this distance matrix (negative D2 floored at 1e-30; count reported).
Prediction if the C rank-1 positivity is estimation blur: r_1 rises as k falls (C_10 > C_25 > C_49)
and r_1(C_deb) < r_1(C_49), near or below 0. If r_1(C_deb) stays about +0.27, the rank-1 positivity is a
property of the centroid configuration itself.

## ADDENDUM 2 (post hoc, after X2b ran)

The X2b C_deb handling (negative debiased D2 floored at 1e-30) is defective: a floored entry becomes that
query's nearest neighbour at 1e-15 distance and adds about 35 to its log ratio, and 94-99% of draws have
2-8 such entries (1-4 pairs). X2b2 recomputes the debiased cloud two ways, reported side by side with
the floored version: C_deb_rm = points in any non-positive pair removed from the cloud entirely (N drops by
<= 8 of 1000); C_deb_rx = those query rows excluded from the mean, cloud otherwise unchanged.
The prediction is unchanged (r_1 below C_49's +0.27, near or below 0).

## ADDENDUM 3 (post hoc, after X2b2; before running X2c)

Arm B rescales the image residuals r_i but not the estimation noise inside the 49-image population means,
and X2b shows that noise alone gives r_1 = +0.27 in the centroid-only cloud. So B's rank-1 residue (+0.35)
still contains each network's own blur. X2c (one_per_class, same 5 draws, tau* = 0.78763) recomputes B
(must reproduce stage 2) and B_deb: B's squared distances minus v_i + v_j (the same unbiased
mean-noise terms as C_deb), with points in any non-positive pair removed (as C_deb_rm).
Prediction if all of the rank-1 positivity is blur: r_1(B_deb) <= +0.20 and below r_1(B).
If r_1(B_deb) stays about +0.35, something other than blur (residual shape, or residual-centroid
alignment) carries the remainder.

## ADDENDUM 4 (post hoc, after X2c; before running X2d)

X2c: B_deb gives r_1 = +0.32 (B = +0.35), so the B residue is not mean-estimation noise. Remaining
candidates are properties of the residual vectors other than their median length: their alignment with
the image's own class position (an image drifting toward a confusable neighbouring class) or their shape
(anisotropy, cross-class correlation). X2d (one_per_class, same draws, tau* = 0.78763):
- E0 shuffled residuals: x_i' = mu_pop(y_i) + r_pi(i), pi a fixed random permutation of the 1000 drawn
  points (seed 20260926 + draw). Breaks residual-to-own-class alignment; keeps the residual set (norms,
  shape) and therefore the network's blur.
- E  shuffled and tightness-equalised: mu_pop(y_i) + (tau*/tau) r_pi(i).
- Descriptive: align = mean_i cos(r_i, mu_pop(nn_c(i)) - mu_pop(y_i)), nn_c(i) = the nearest other population
  centroid to class y_i; and the same for shuffled residuals (null).
Prediction if alignment carries the remainder: r_1(E) <= +0.20 and below r_1(B) = +0.35, while
r_1(E0) stays clearly positive (blur still present). If r_1(E) ~ r_1(B), residual shape carries it.

## ADDENDUM 5 (post hoc, after X2d; before running X2e) — last arm

X2d: E (shuffled + equalised) r_1 = +0.38 ~ B (+0.35); E0 (shuffled only) = +0.62 ~ A. Residual-to-own-class
alignment is not the carrier. What B leaves unequalised is the rest of the residual-norm distribution
(its spread and tail around the median; B equalises only the median) and residual directions (shape).
X2e (one_per_class, same draws):
- BD: x_i' = mu_pop(y_i) + tau* . median centroid distance . r_i/||r_i|| (every residual has the same length,
  tightness = tau*): removes all norm-based blur differences, keeps only residual directions.
- BE: x_i' = mu_pop(y_i) + (tauE*/tauE) r_i with tauE* = 0.88246 (median over networks of the one_per_class
  mean energy tightness): equalises the mean-square version instead of the median version.
Prediction if the whole rank-1 association is norm-based blur: r_1(BD) <= +0.20. If r_1(BD) stays ~ +0.35,
residual directions (shape) carry the remainder. BE is descriptive (does the choice of tightness statistic
matter?). No further arms after X2e.
