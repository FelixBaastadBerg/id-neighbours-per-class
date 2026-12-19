# Pre-registration: near-duplicate depth, test 3 — same-K hierarchy arms (dream_derivations.md §3, test 3)

Frozen: Fri Sep 25 17:20:57 BST 2026 — written before any draw of these designs was made or read by a network, and before the results
of tests 1 and 2 were read. Known when writing (design feasibility only): the devkit tree (meta.mat) has 578 immediate
parents of the 1000 leaves, 51 of them with >= 4 leaf children; 38 leaves have more than one immediate parent.

## Claim under test
The crossing of the full estimate's correlation profile sits near n*/m ~ 1 + mean q_dup, where q_dup is the number of
near-duplicate class means per class inside the probe. At fixed K and m, a probe rich in WordNet siblings should
therefore cross later than a sibling-poor one, by about m (qdup_heavy - qdup_light).

## Data
- Networks: the 222 head-checked ImageNet networks (<cluster> iclr_vision feats_val / feats_np_val / feats_fam_val,
  *__V.npy), minus any excluded by test 1's head check (count reported).
- Images: the validation pool (50 per class; data_val/V_y.npy, class index = sorted-WNID order).
- Hierarchy: ILSVRC2012_devkit_t12/data/meta.mat on disk (parsed by P/iclr_v_E10/scripts/dups_wordnet.py);
  "immediate parent" = every synset whose children list contains the leaf; kids(p) = leaves with p among their
  immediate parents. "Superclass" in the dream's "one class per superclass" is taken to be this immediate parent.
- Error: log err5_matched (P/v77_new_work/err_audited.csv). m = 20, K = 100.

## Designs (three seeded draws each, s = 0, 1, 2; numpy default_rng)
Sibling-heavy, draw s: rng = default_rng(20260926 + s). Eligible parents = those with >= 4 leaf children, in sorted
devkit-id order; walk rng.permutation of that list; for each parent p, avail = sorted(kids(p) minus classes already
chosen); if len(avail) >= 4, take a group of 4 = rng.choice(avail, 4, replace=False); stop at 25 groups (100 classes).
Sibling-light, draw s: rng = default_rng(20260936 + s). Parents with >= 1 leaf child, sorted devkit-id order; walk
rng.permutation of that list; for each parent p, cand = sorted leaves c in kids(p) none of whose immediate parents is
an immediate parent of an already chosen class; if cand is non-empty take one = rng.choice(cand); stop at 100 classes.
(Hence no two chosen classes share any immediate parent.)
Images, both designs: then, with the same rng, for each chosen class in ascending class index,
rng.choice(its 50 validation images, 20, replace=False). N = 2000.

## Definitions
Full estimate (paper Equation 2): per network, design and draw, Euclidean distances among the 2,000 probe features
(float64), L_n = mean_i log(D_{i,(2n)} / D_{i,(n)}), dhat_n = kappa_n / L_n, at the paper's grid
n in {1, 2, 3, 4, 5, 7, 10, 15, 20, 30, 40, 60, 80}.
Profile: r(n) = Pearson r(log dhat_n, log err5_matched) across the networks, separately for each design and draw.
Crossing n*: the first grid index i (increasing n) with r(n_i) > 0 >= r(n_{i+1}); linear interpolation in n,
n* = n_i + (n_{i+1} - n_i) r(n_i) / (r(n_i) - r(n_{i+1})). Undefined if there is no such sign change.
qdup (test 1's structural count restricted to the design's classes): per network, with test 1's class means mu_a
(all 50 validation images) and radii rho_a (median residual norm), q_net = (1/100) sum_{a in C} #{b in C, b != a :
||mu_a - mu_b|| <= rho_a}; qdup = mean of q_net over the networks. One value per design and draw.

## Criterion (from dream_derivations.md §3, test 3)
For each draw s: Delta_s = n*_heavy,s - n*_light,s and Pred_s = m (qdup_heavy,s - qdup_light,s), m = 20. Draw s passes
iff both crossings are defined, Pred_s > 0 and Delta_s / Pred_s lies in [1/1.5, 1.5] (within a factor 1.5).
PASS iff all three draws pass (heavy draw s paired with light draw s). Otherwise FAIL.

Reported alongside (descriptive, no criterion): r(n) profiles; n*/m against 1 + qdup per design and draw; the paper's
convention (log-interpolated zero; profile of log of the draw-mean dhat) for each design pooled over draws; the
share of chosen classes with at least one sibling in the design.

All outcomes reported, pass or fail. Scripts: P/iclr_v_E10/scripts/dups_t3_*.py; outputs P/iclr_v_E10/data/dups/.
