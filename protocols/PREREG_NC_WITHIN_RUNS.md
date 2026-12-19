# Frozen: NC1 and NC2 within training runs (vE6 feedback S1) and the late positive branch (S4)

Date frozen: Fri Sep 25 12:25:56 BST 2026 (Fri Sep 25 11:25:56 UTC 2026), output of `date`.

Written before any correlation below was computed. Read before freezing: file layouts, run lists,
feature shapes and dtypes, and the scripts that produced the recorded estimates
(`surrogate_compute.py`, `eval_density.py`, `trajfeat*.py`, `cdcv_val.py`, `train_nc2.py`). Not read or
computed: any NC1 or NC2 value on probe features, any within-run or across-run correlation for S1, any
per-epoch correlation for S4 (`figE5_surrogate_app_numbers.txt` was not opened). The only prior
information about S4 is the feedback's description of the paper's checkpoint panels (epochs 48 and 80).

## Source, verbatim (`<notes>`, §5)

> **S1. Compression is NC1 and expansion is NC2, within runs** [own]. Compute NC1 = tr(Σ_W Σ_B⁺)/K and NC2
> (the standard deviation of cosines between centred class means, as in Appendix D) per stored checkpoint: the
> 20 pre-registered runs at their two checkpoints and the 366 checkpoints of the 61-run cohort. Within each
> run, correlate the change in log d̂ at m/2 with the change in log NC1 (expected positive) and the change at
> 4m with the change in NC2 (expected negative); across the 20 runs, the same two correlations on the
> two-checkpoint differences. Criterion: on the checkpoint cohort, median within-run ρ ≥ +0.7 and ≤ −0.7
> respectively, with the expected sign in at least three quarters of runs; across the 20 runs, the same signs
> with |r| ≥ 0.6.

> **S4. The positive branch appears late in training** [own]. Figure 11's checkpoint panels show the
> correlation with error negative at every count at epoch 48 and the vision pattern at epoch 80. Verify on the
> checkpoint numbers across the 61 runs at each stored epoch. Criterion: r at n = 1 ≤ 0 at the earliest epoch
> and ≥ +0.4 at the last.

## Hypotheses (S1)

- **H1 (compression is NC1).** Within a run, the change in log d̂ at n = m/2 has the same sign as the change
  in log NC1 (expected positive correlation).
- **H2 (expansion is NC2).** Within a run, the change in log d̂ at n = 4m has the opposite sign to the change
  in log NC2 (expected negative correlation).
- The same two relations hold across the 20 pre-registered runs on the epoch 48 → 100 differences.

## Definitions

- **Estimate.** Two-shell estimate d̂_n = (ψ(2n) − ψ(n)) / mean_i log(D_i,(2n) / D_i,(n)) on one probe draw,
  averaged (arithmetic mean) over the design's draws, then logged: exactly the recorded values.
- **NC1** = tr(Σ_W Σ_B⁺)/K on the probe points of one draw, with
  Σ_W = (1/S) Σ_i (h_i − μ_{y_i})(h_i − μ_{y_i})ᵀ, Σ_B = (1/K) Σ_c (μ_c − μ̄)(μ_c − μ̄)ᵀ, μ̄ the mean of the
  K class means, and Σ_B⁺ the pseudo-inverse over the top min(K − 1, D) eigenpairs of Σ_B (its rank for
  generic class means). Averaged (arithmetic mean) over the draws, then logged. Normalising constants do
  not affect changes in log NC1.
- **NC2** = the standard deviation of the cosines between centred class means, as in Appendix D: exactly the
  statistic of `mechanism_nc2/cluster_scripts/cdcv_val.py`, which produced `\RNCEIGHTY`
  (B = μ_c − μ̄, U = B/‖B‖ row-wise, all off-diagonal entries of UUᵀ, sample standard deviation with
  ddof = 1), on the probe points of one draw; averaged over the draws, then logged.
- **Probe draws: the estimate's own.**
  - 61-run cohort (`surrogate_compute.py`, CIFAR-100 block): `rng = default_rng(20261005)` on the CIFAR-100
    test labels; for m in (20, 5), in that order, five class-stratified draws of m images per class.
  - 20 runs (`eval_density.py`): `rng = default_rng(20260917 + m)`; the five class-stratified draws
    (the uniform draws that follow are not used).
- **m.** m = 20 throughout the primary analyses: it is the class size of the paper's checkpoint analysis
  (the checkpoint panels of the surrogate figure and Table E_surr) and a class size of every one of the 20
  runs; n = m/2 = 10 and n = 4m = 80 are exact grid counts in both designs.
- **Recorded values used for log d̂.** Cohort: `experiments/trajectory/surrogate_compute_v1/sweeps.csv`
  (pop CK, design m20, kind real) with errors from `stats.csv`. 20 runs: `mechanism_nc2/density.csv`
  (draw = strat).
- **Features.** The stored penultimate CIFAR test features, float32 (`traj/feats_density`,
  `traj/feats_interv`, `traj/feats_wd` on the cluster). Head check before use: d̂_1, d̂_10 and d̂_80
  recomputed from the stored features on the same draws must match the recorded values (median relative
  difference below 1e-4, every checkpoint below 1e-3). A failed head check stops that part; it is reported,
  not patched.

## Data availability, known before freezing

- **20 pre-registered runs** (CIFAR-10 and CIFAR-100, ResNet-18 and VGG-11-BN, seeds 5–9): features stored
  at all 14 checkpoints, including epochs 48 and 100 (`traj/feats_density/<run>/e048.npy`, `e100.npy`).
- **61-run cohort** (CIFAR-100; 10 in `traj/runs`, 10 in `traj/runs_density`, 20 in
  `traj/runs_intervention`, 21 in `traj/runs_wd`; epochs 16, 24, 32, 48, 64, 80): per-epoch features are
  stored for **51 runs** (306 checkpoints): runs_density (10), runs_intervention (20) and runs_wd (21). The
  10 runs in `traj/runs` (ResNet-18 and VGG-11, seeds 0–4) have stored checkpoints but no stored features;
  their recorded estimates were computed from features extracted on the fly and never saved. Under the task
  rule (stored features only; no new extraction, no training) they are **not analysed for S1**.
- **S4** needs no features: log d̂_1 and the test error of all 366 checkpoints are recorded in
  `sweeps.csv` and `stats.csv`, so S4 uses all 61 runs.

## S1: statistics

- **Within-run statistic (cohort).** For each analysed run, Spearman ρ over its six stored checkpoints
  between the change in log d̂_10 and the change in log NC1, each change measured from the run's earliest
  stored checkpoint (epoch 16); likewise ρ between the change in log d̂_80 and the change in log NC2.
  (Spearman on changes from one fixed reference checkpoint equals Spearman on the levels.)
- **Across-run statistic (20 runs).** Pearson r across the 20 runs between
  Δ log d̂_10 = log d̂_10(e100) − log d̂_10(e48) and Δ log NC1 over the same pair; likewise between
  Δ log d̂_80 and Δ log NC2; m = 20, CIFAR-10 and CIFAR-100 pooled.

## S1: criterion (verbatim above), operationalised

- C1: median over analysed cohort runs of ρ(Δ log d̂_10, Δ log NC1) ≥ +0.7.
- C2: median over analysed cohort runs of ρ(Δ log d̂_80, Δ log NC2) ≤ −0.7.
- C3: ρ(Δ log d̂_10, Δ log NC1) > 0 in at least three quarters of analysed runs.
- C4: ρ(Δ log d̂_80, Δ log NC2) < 0 in at least three quarters of analysed runs.
  (A zero or undefined ρ counts as not having the expected sign.)
- C5: across the 20 runs, r(Δ log d̂_10, Δ log NC1) ≥ +0.6.
- C6: across the 20 runs, r(Δ log d̂_80, Δ log NC2) ≤ −0.6.
- **PASS only if C1–C6 all hold.** Otherwise FAIL.
- **The 10 unanalysed runs.** C1–C4 are evaluated on the 51 analysed runs. I also report whether each would
  hold on all 61 whatever the 10 missing values are: for C1/C2 the worst- and best-case medians (the 10
  missing ρ set to the adverse and to the favourable extreme); for C3/C4 whether the count of 51 already
  reaches 46 (46/61 ≥ 3/4 regardless) or cannot reach it (count ≤ 35). The outcome is stated as
  "PASS / FAIL on the 51 analysed runs", with the 61-run status "holds regardless", "fails regardless" or
  "undetermined without the 10 runs".

## S1: secondary, descriptive (no bar; do not change the outcome)

- The within-run ρ on consecutive changes (five increments per run) instead of changes from epoch 16.
- The cohort at m = 5 (n = 3 and n = 20, the grid counts nearest m/2 and 4m on a log scale).
- Within-run ρ in the 20 runs over their 14 stored checkpoints (epochs 0–100), m = 20.
- Across the 20 runs: Spearman; CIFAR-100 only and CIFAR-10 only; m = 5 (n = 3, 20) and m = 50
  (n = 28, 226).
- The cohort statistics by sub-cohort (runs_density, runs_intervention, runs_wd).

## S4: statistic and criterion

- **Statistic.** At each stored epoch e ∈ {16, 24, 32, 48, 64, 80}: Pearson r across the 61 networks (one
  checkpoint per run) between log d̂_1 (design m20, five draws averaged, as recorded) and log test error at
  that checkpoint. This is the definition the paper's caption states for these panels
  ("correlation of log d̂_n with log error across networks").
- **Criterion (verbatim above), operationalised:** r(e = 16) ≤ 0 and r(e = 80) ≥ +0.4. **PASS only if
  both hold.**
- **Secondary, descriptive.** The variant the figure script computes (raw d̂_n against log error, as in
  `plot_surrogate.py` / `figE5_surrogate_app.py`); Spearman; percentile bootstrap 95% intervals over
  networks (2000 resamples, seed 0); the whole curve over n at each epoch; the m5 design; the 51-run subset
  recomputed from stored features as a check.
- **Caveat stated in advance.** The 61 runs are not independent draws (four sub-cohorts sharing recipes and
  seeds); r is descriptive of this cohort.

## Outputs

`paper_iclr/iclr_v_E6/data/ncruns/` (REPORT.md, per-checkpoint CSVs, fetch.sh),
`paper_iclr/iclr_v_E6/numbers/vE6_ncruns.tex` (prefix `NR`), scripts in `paper_iclr/iclr_v_E6/scripts/`.
No .tex of the paper is edited; nothing in `iclr_v_E5/` or earlier is touched.
