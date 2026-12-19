# Frozen: causal feature-space intervention on residual-norm tails (protocol 35)

Date frozen: 2026-09-15. Frozen before any computation below.

**Motivation.** Protocols 30, 31 and 33 linked the negative branch to
within-class residual-norm tails correlationally. Review A (v12) asked for an
intervention.

**Data.** ImageNet validation features; TV (51) and TIMM (72) networks;
protocol 13 draws for designs K1000_m2 and K100_m20 (4 cells). Class means
and residuals use all 50,000 images.

## Interventions (applied to every point, class means fixed, residual directions kept)

- **T_norm (tails removed):** every residual norm is set to its class median.
- **T_cap (tail capped):** residual norms above the class 90th percentile are
  shrunk to that percentile.
- **T_ctrl (matched control):** in each class, a random 10% of points (the same
  count as T_cap acts on) have their norm set to the class 90th percentile.
  Points farther out move inward and points closer in move outward, so the
  control moves the same number of points without targeting the tail.
- **Real:** no intervention.

## Outcomes per cell

- **Negative-branch rank:** n* is the rank where the real r(ID_n, error) is
  most negative; the outcome is ρ = r_T(n*) / r_real(n*).
- **Band rank:** n_b = g(m/2); the outcome is β = r_T(n_b) / r_real(n_b).

## Hypotheses

- **I1.** Under T_norm, ρ ≤ 0.3 in ≥ 3/4 cells: the negative branch vanishes
  when tails are removed.
- **I2.** Under T_norm, β ≥ 0.7 in ≥ 3/4 cells: the separability branch
  survives.
- **I3.** ρ(T_cap) < ρ(T_ctrl) in ≥ 3/4 cells: capping the tail removes more of
  the negative branch than a matched non-tail change.
- **Primary: I1 and I2.**
