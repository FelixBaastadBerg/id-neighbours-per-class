# Frozen: is the negative branch carried by differences in scale between classes? (protocol 37)

Date frozen: 2026-09-15. Frozen after the protocol 35 outcome, before any
computation below.

**Basis.**
- In protocol 35, setting each residual norm to its class median (T_norm)
  removed only 15–37% of the negative branch (I1 0/4).
- T_norm keeps each class's median norm, so it keeps between-class scale
  heterogeneity. Protocol 24 found that this heterogeneity absorbs the high-rank
  relation.

**Data, cells, draws and outcomes.** As in protocol 35: ρ at the real n*, and β
at the band rank.

## Interventions (class means fixed)

- **T_cls:** each class's residuals are scaled by s̄/s_c, where s_c is the class
  median residual norm and s̄ is the median of s_c over classes. Within-class
  norm variation and directions are kept; scale differences between classes are
  removed.
- **T_glob:** every residual norm is set to s̄, with directions kept (T_norm
  plus T_cls).
- **T_perm (control):** the class scale factors s̄/s_c are applied under a
  random permutation of classes (seed 20261004). Heterogeneity is kept but
  reassigned.

## Hypotheses (4 cells)

- **J1.** ρ(T_cls) ≤ 0.5 in ≥ 3/4 cells.
- **J2.** ρ(T_glob) ≤ 0.3 in ≥ 3/4 cells.
- **J3.** ρ(T_cls) < ρ(T_perm) in ≥ 3/4 cells.
- **J4.** β(T_cls) ≥ 0.7 in ≥ 3/4 cells.
- **Primary: J1 and J3.**
