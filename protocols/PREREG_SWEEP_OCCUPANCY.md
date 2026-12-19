# Frozen: occupancy at rank 4m in the CIFAR-100 regulariser sweeps (T2.1 of vE4_plan.md)

Date frozen: 2026-09-25 00:33:34 BST. Written before any value below is computed or inspected.

**Question.** Theorem 1 (occupancy response) predicts that where the rank-4m shell still holds classmates, the
measurement cannot follow the centroid-only readout. Do the two CIFAR-100 regulariser sweeps, where the measurement
at 4m does not follow the centroid readout, still have classmates in the rank-4m shell?

**Data (stored; nothing new is extracted).**
- Sweeps: P/mechanism_nc2/traj_csv/family_geom.csv, src in {wd, interv} (21 weight-decay and 20 label-smoothing+WD
  networks), final checkpoint as stored, m = 20, rank n = 80 (4m): P_n = P_hat_{4m}, P_2n = P_hat_{8m}; log dhat at n = 80.
  Draw-averaged per network.
- Control: ImageNet main collection (pop == main, 139 networks) on the stratified probe K = 100, m = 20,
  P/mechanism_nc2/purity/pur_*.csv, design strat_K100_m20, n = 80, draw-averaged.

**Criterion (fixed now).** PASS iff BOTH: (a) the median P_hat_{4m} in each sweep is at least twice the ImageNet-main
median; (b) within each sweep, |Pearson r| between P_hat_{4m} and log dhat_{4m} across networks is >= 0.7.
Report both sweeps separately; PASS requires both sweeps to meet (a) and (b). Report the outcome either way.
