# Pre-registration: the reversal within single training runs (vE8_experiments.md item 1)

Frozen: Fri Sep 25 16:55:59 BST 2026 — written before any of the correlations below was computed.

Data (stored, no new extraction): the 51-run checkpoint cohort with stored features
(paper_iclr/iclr_v_E9/data/ncruns/cohort_checkpoints_m20.csv: 306 checkpoints, columns test_err, logd_10, logd_80;
stratified probe m = 20, so n = m/2 = 10 and n = 4m = 80), and the 20 pre-registered CIFAR runs at epochs 48 and
100 (paper_iclr/iclr_v_E9/data/ncruns/runs20_checkpoints.csv, m = 20 rows; logd_10, logd_80, test_err).

Statistic. For each run of the 51-run cohort: Spearman correlation across its checkpoints of log dhat at n = m/2
with log test error, and of log dhat at n = 4m with log test error. A run has the sign pair (+, -) when the first
is > 0 and the second < 0. For each of the 20 pre-registered runs (two checkpoints): the pair is (+, -) when
test error fell from epoch 48 to 100, log dhat at n = m/2 fell, and log dhat at n = 4m rose.

Criterion. PASS if the pair (+, -) holds in at least three quarters of the 51 runs (>= 39) AND in all 20
pre-registered runs. Otherwise FAIL. Reported either way (ledger; Appendix C.7 on failure).

Caveat recorded in advance: with about six checkpoints per run, a within-run Spearman of +/-1 says only that both
quantities are monotone in training time.
