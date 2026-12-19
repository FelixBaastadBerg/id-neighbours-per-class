# Frozen: does the geometry surrogate work only because distances concentrate? (protocol 43)

Date frozen: 2026-09-15. Frozen before computation. Asked for by v15 review A
(W3): in high dimension, pairwise distances are nearly fixed by norms, so Eq. 3
may succeed by construction.

**Populations, draws, targets.** As in protocol 40: 7 populations (TV, TIMM, R50,
SSL, TR, CZ, CK); primary designs (ImageNet K100_m20, CIFAR m = 20); target log
error.

## Variants (per network)

- **PCA-d features.** Evaluation features are centred and projected onto their
  top-d principal components of the global covariance, for d ∈ {16, 32}.
  Concentration of distances is much weaker at these dimensions.
- On each PCA-d cloud, compute real ratio-ID sweeps and the Eq. 3 surrogate built
  from that cloud's class means, per-point centroid distances and pooled
  within-class covariance (seeded as in protocol 40).
- **Neighbour overlap (descriptive).** On the first draw at n = 40, the mean over
  points of |N_real(i) ∩ N_surr(i)| / 40, where N are the 40 nearest neighbours.
  Reported for full-D (S_geo rebuilt as in protocol 40) and for PCA-16.

## Hypotheses (7 populations)

- **Q1 (primary).** At d = 16, RMSE between the surrogate curve and the real
  PCA-16 curve r(ID_n, log err) is below the population-average baseline in
  ≥ 5/7 populations. The baseline is the mean real PCA-16 curve of the other six
  populations, as in protocol 42.
- **Q2.** At d = 16, reversal status (protocol 38 definition) of surrogate and real
  PCA-16 curves matches in ≥ 5/7.
- **Q3.** Same as Q1 at d = 32.
- **Descriptive.**
  - Whether the real PCA-16 and PCA-32 curves reverse at all.
  - Neighbour overlap, full-D against PCA-16.

## Additions from v15 review B (frozen at the same time, before computation)

- **Hubness-reduced neighbourhoods.** On full-D real features, distances are
  replaced by CSLS-scaled dissimilarities: d'(i,j) = d(i,j) − ½(ρ_i + ρ_j), where
  ρ_i is the mean distance from i to its 10 nearest neighbours within the draw.
  Neighbour ranks come from d', and the ratio estimator is then applied to the
  original d at those ranks (kind real_csls).
- **Whitened features.** Features are PCA-whitened: projection onto components
  with eigenvalue > 1e-6 × max, divided by √eigenvalue (kind real_white).
- **Within-class effective rank (descriptive).** Participation ratio of the pooled
  within-class covariance, per network; population median reported against
  surrogate RMSE.
- **Q4.** Reversal status on real_csls matches real full-D (protocol 40) in
  ≥ 5/7 populations: the reversal is not a hubness artefact.
- **Q5 (descriptive).** Reversal status and curve of real_white.
