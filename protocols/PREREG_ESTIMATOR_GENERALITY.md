# Frozen: is the reversal specific to the ratio estimator? (protocol 53)

Date frozen: 2026-09-16. Frozen before computation. Asked for by v19 review B as
the single most valuable addition.

**Data.** ImageNet validation features; TV (51) and TIMM (72); protocol 13 draws;
designs K100_m20 (m = 20) and K1000_m2 (m = 2), giving 4 cells. Outcome: top-5
error, as in Section 3.

## Estimators (all at matched supports, grid ranks n with 2n ≤ S/4)

- **ratio2:** the paper's moment ratio estimator on (n, 2n).
- **ratioc:** moment ratio on (n, cn) for c ∈ {1.5, 3, 4}.
- **gride_ml:** GRIDE maximum likelihood at n1 = n, n2 = 2n (the published
  likelihood, not the moment form).
- **twonn_fit:** the published TwoNN fit (10% discard, regression through the
  origin), defined at n = 1.
- **mle_moment(k) and mle_point(k)** at k = 2n: the moment form the paper uses,
  and the per-point average of Levina–Bickel estimates.
- **mle_high(k):** a rank-weighted MLE that drops the lowest half of ranks, using
  only j ∈ [k/2, k]. This directly tests the paper's untested explanation for why
  MLE-ID stays positive at m = 20.
- **localpca:** a non-ratio estimator. The number of eigenvalues of the local
  covariance of the n nearest neighbours needed to reach 90% of the variance,
  averaged over 200 random queries per draw, at n ∈ {10, 40, 113}.

## Outcome per estimator and cell

The curve r(estimate at rank n, error), and reversal status: some n above
g(m/2) with r < −0.2 and a network-bootstrap (2,000 resamples, seed 0) upper
bound < 0.

## Hypotheses

- **E1 (primary).** gride_ml reverses in ≥ 3 of 4 cells, and the ratioc family
  reverses in ≥ 3 of 4 cells for each c.
- **E2 (primary; the untested explanation).** Both parts must hold:
  - mle_moment reverses at K1000_m2 but not at K100_m20, reproducing protocol 42;
  - mle_high reverses at K100_m20 in ≥ 1 of 2 network sets.
- **E3.** localpca reverses in ≥ 2 of 4 cells.
- **Descriptive.** Agreement across networks between twonn_fit and ratio2 at
  n = 1; all curves.

## Execution log

- 2026-09-16: the first run (jobs 46673473/46673474) was **void**. `estgen_compute.py`
  was derived from the protocol 52 script and inherited its design restriction, so
  only K100_m20 was computed: the two K1000_m2 cells of every hypothesis were
  missing and the analysis counted them as non-reversals, capping every "of 4"
  count at 2. It also ran all seven populations instead of TV and TIMM.
  The resulting report was inspected before the cause was found; it is discarded
  in full. No hypothesis, bar or estimator was changed in the light of it: E1, E2
  and E3 stand exactly as frozen above. Fix: restore both designs and restrict the
  populations to TV and TIMM, then re-run.
