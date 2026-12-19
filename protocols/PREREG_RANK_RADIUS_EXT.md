# PREREG_RANK_RADIUS_EXT (protocol 57): is the operative variable ranks per class, or class exhaustion?

Frozen 2026-09-16, before any computation on the extended grid or on the third predictor.

## Disclosure

Protocol 54 has run and we have seen its outcome: at $K=100$, $m=20$ the rank predictor beat
the radius predictor 16 of 16 defined cells. This protocol extends that design in the two
ways a reviewer identified as decisive, and its outcome is unseen.

## Why

Two defects in protocol 54, both real.

1. **$m$ never varied.** With $m$ fixed at 20, $n/m$ varies only through $n$, so the design
   cannot distinguish "ranks per class" from "ranks". The per-class normalisation --- the
   whole content of the title --- was inherited from observational designs where $m$ is
   confounded with everything else that changes with it.
2. **Both arms are invariant to the most plausible rival.** Arm B is a monotone radial map,
   so within-class radial ranks are preserved exactly; arm A fixes ranks per class by
   construction. Every rank- or quantile-based description of the neighbourhood is therefore
   left invariant in both arms: the same-class count consumed, the fraction of the class
   exhausted, the expected cross-class fraction at the outermost rank. These are exactly the
   quantities our own Proposition 1 and Theorem 2 say do the work. Protocol 54 had close to
   zero power against them, so it refuted radius rather than identifying ranks.

Our own crossing law compounds this: $n^\dagger=0.43\,m\,K^{0.30}$ means $n^\dagger/m$ varies
by a factor of about 3.5 over the $K$ we study, so ranks per class alone do not fix the
crossing.

## Design

Both arms of protocol 54 (arm A radius-biased sampling $\beta\in\{0,\pm1.5,\pm3\}$; arm B
radial warp $\gamma\in\{0.6,1,1.6\}$), now crossed with $m\in\{5,20,40\}$ and
$K\in\{100,1000\}$, on TV, TIMM and R50. Five draws per cell, as before.

## Three predictors, each calibrated once on the unbiased scheme

- **Rank.** $n^\dagger$ stays at the same $n/m$.
- **Radius.** $n^\dagger$ stays where the normalised-radius curve reaches the calibration radius.
- **Class exhaustion (new).** $n^\dagger$ stays where the expected number of same-class points
  consumed among the $n$ nearest neighbours matches its calibration value. We report the same
  contest against the expected cross-class fraction at rank $n$ as a secondary form.

## Frozen decisions

- **E1.** Rank beats radius on median $|\log(\text{predicted}/\text{observed})|$ over the
  extended grid, replicating protocol 54 at the new $(K,m)$ cells.
- **E2 (primary).** Rank beats **class exhaustion** on the same statistic, and is closer in
  more than half of defined cells.
- **E3.** The winning margin exceeds the noise floor, defined as the between-draw SD of
  $n^\dagger$ within a single scheme, which we report for every cell.
- **E4.** We report the branch magnitude at each scheme alongside the crossing location, so
  arm A doubles as a test of our Section 3.1 claim that centroid-distance dispersion carries
  the negative branch. Stated in advance: if dispersion is manipulated over
  $\beta\in\{-3,+3\}$ and the branch magnitude does **not** move, Section 3.1 needs
  qualification and we will say so.

## Stated falsifier

If class exhaustion beats ranks per class (E2 fails), then $n/m$ is a proxy and not the
operative variable. We will rescope the paper's claim to the combinatorial variable, change
the title accordingly, and report protocol 54 as having refuted only the metric rival. We
will not retain "ranks per class decide" if E2 fails.

---

## Execution log

**2026-09-16. E1, E2, E3 pass; E4 fails against us and we are acting on it.**

- **E1** rank vs radius: median $|\log|$ error 0.063 vs 0.440, rank closer in 86/88 defined
  cells. Replicates protocol 54 on a grid where $m$ varies, so the result is no longer
  confounded between "ranks per class" and "ranks".
- **E2 (primary)** rank vs class exhaustion: 0.061 vs 0.427, rank closer in 77/86. The
  combinatorial rival that both arms of protocol 54 left invariant is now tested directly and
  loses. The stated falsifier (rescope to the combinatorial variable, change the title) is
  NOT triggered.
- **E3** noise floor: median between-draw SD of $\log n^\dagger$ = 0.006; the rank-vs-exhaustion
  margin is 0.366, about 60x the floor. The win is not estimation noise.
- **E4 FAILS.** Arm A manipulates the within-class distribution of centroid distances by
  design. The negative-branch magnitude moved by more than 0.15 in only 3 of 18 cells
  (median spread 0.043). We wrote in advance: "if dispersion is manipulated over
  beta in {-3,+3} and the branch magnitude does not move, Section 3.1 needs qualification
  and we will say so." It did not move, so Section 3.1 is qualified in the paper: the
  interventions of protocols 35 and 37 show that *equalising* centroid distances abolishes
  the branch, but re-weighting which points are sampled across a wide dispersion range does
  not modulate its magnitude. Those two facts are not the same claim, and we no longer state
  the stronger one.

**Not uniform.** Class exhaustion wins outright in two arm-B cells (TV K=1000 m=20 and m=40
at gamma=0.6), and 22 of 108 cells are undefined because a predictor produced no prediction.
Both are reported rather than dropped.
