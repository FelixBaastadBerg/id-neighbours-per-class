# Pre-registration: near-duplicate depth, test 1 — count s (dream_derivations.md §3, test 1)

Frozen: Fri Sep 25 17:17:54 BST 2026 — written before any class mean, residual radius, near-duplicate count or WordNet sibling count
of this test was computed.

## Claim under test
Above the class size the class-means-only estimate reads the q1-th and q2-th nearest class means. If class a has
q_dup(a) near-tied ("near-duplicate") other class means, the layout signal starts when q1 > mean q_dup, so
n*/m ~ 1 + mean q_dup. With K classes drawn uniformly from 1000, mean q_dup(K) = s (K-1)/999, where s is the mean number
of near-duplicate classes per class in ImageNet-1k. The fitted crossing line n*/m = 0.98 + 0.0016 (K-1)
(paper macros \KAFFB = 0.98, \KAFFA = 0.0016, 95% CI \KAFFACI = [0.0015, 0.0017]) therefore asserts s ~ 1.6.

## Data
- Networks: the 222 head-checked ImageNet networks, <cluster> <features>,
  caches feats_val (139), feats_np_val (55), feats_fam_val (28), files *__V.npy (never feats_nc2).
- Images: the full validation set as cached (50,000 images, 50 per class), labels data_val/V_y.npy
  (class index = sorted-WNID order, the order of the networks' own heads).
- Head check (per network, before use): leave-one-out 1-NN accuracy (Euclidean) on a uniform 2,000-image subset
  (numpy default_rng(20260924).choice(50000, 2000, replace=False), as vE9 oneimg_compute.py). A network is usable
  only if this accuracy is >= 0.10 (100x chance). Failing networks are listed and excluded; the count is reported.
  Nearest-class-mean accuracy on all 50,000 images is reported alongside (descriptive).
- WordNet hierarchy: the ImageNet devkit on disk, <features>
  imagenet_1k/ILSVRC2012_devkit_t12/data/meta.mat (synsets: ILSVRC2012_ID, WNID, children). Nothing is downloaded.
  Cross-checked against iclr_vision/wordnet_tree.json (agreement reported).

## Definitions (structural count; no free constant)
Per network, features in the cached space (float64, no normalisation):
- class mean mu_a = mean of the 50 validation features of class a;
- residuals r_i = x_i - mu_{y_i}; residual radius rho_a = median over the 50 images of class a of ||r_i||;
- D_ab = ||mu_a - mu_b||;
- near-duplicate count of class a: s_a = #{ b != a : D_ab <= rho_a } (class a's own radius);
- per-network count s_net = (1/1000) sum_a s_a.
Summary over networks: s = mean of s_net over the usable networks (PRIMARY); also median and IQR (25th/75th
percentiles) over networks; 95% family-clustered bootstrap interval of the mean (families = column "lineage" of
P/exp0924/X5_primary_confirmatory/lineage_map.csv, whole families resampled with replacement, 2,000 resamples,
default_rng(20260925), percentile 2.5/97.5). Per-population means (main / NP / FAM) descriptive.

WordNet count (network-free): leaves = the 1000 synsets with ILSVRC2012_ID <= 1000. Immediate parent(s) of leaf a =
every synset whose children list contains a. w_a = number of other leaves b != a sharing at least one immediate
parent with a. W = (1/1000) sum_a w_a. If any leaf has more than one immediate parent, that is reported, with W also
computed from the first-listed parent only (descriptive).

## Criterion (from dream_derivations.md §3, test 1)
PASS iff s (structural definition, mean over networks and classes) lies in [1.2, 2.2]. Otherwise FAIL.

Consistency with the fitted slope (reported, second verdict): s(K) = s (K-1)/999 is CONSISTENT with the fitted
crossing slope iff s/999 lies inside the slope's 95% interval [0.0015, 0.0017], i.e. s in [1.4985, 1.6983]
(s ~ 1.6). Also reported: whether the family-clustered 95% interval of s overlaps [1.4985, 1.6983].
The WordNet count W is reported descriptively (whether it lies in [1.2, 2.2] is stated, but it is not the criterion).

All outcomes reported, pass or fail. Scripts: P/iclr_v_E10/scripts/dups_t1_*.py; outputs P/iclr_v_E10/data/dups/.
