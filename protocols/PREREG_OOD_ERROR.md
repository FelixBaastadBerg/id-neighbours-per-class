# Pre-registration: out-of-distribution error from published timm results (vE8_experiments.md item 2)

Frozen: Fri Sep 25 16:57:05 BST 2026 — written before any correlation with out-of-distribution error was computed.

Data. timm's published results tables (experiments/ansuini_support/results/ext_tables/results-*.csv): ImageNet-V2
(matched frequency), ImageNet-Sketch, ImageNet-R, ImageNet-A, ImageNet-ReaL. Joined by exact model name (with
pretrained tag) to the paper's 222 head-checked networks; torchvision networks only where timm lists the same
weights (e.g. <arch>.tv_in1k for V1, .tv2_in1k for V2); unmatched networks are dropped and counted. Error: top-5
error in percent, log scale (top-1 reported as a sensitivity check). In-distribution error: err5_matched.
Estimates: published design log dhat_n at n = 1 and 80 (fourarm.csv arm A, as in scripts/num_scale.py); stratified
probe (K = 100, m = 20) log dhat_n at n = 10 and 80 (purity/pur_*.csv) and the class-means-only estimate at n = 80.
Primary OOD sets: ImageNet-V2 and ImageNet-Sketch. Secondary: ImageNet-R, ImageNet-A (saturates), ReaL.

Statistics. (a) For each OOD set, Pearson r of log dhat_n with log OOD error at the four counts above (does the
switch hold). (b) For each OOD set, the partial correlation of the log class-means-only estimate at 4m with log OOD
error given log in-distribution top-5 error, across all matched networks. Intervals: family-clustered bootstrap,
2,000 resamples, 95% percentile, families from the lineage map (singleton families count once).

Criterion (new-finding bar). PASS if the partial correlation (b) has |r| >= 0.3 with an interval excluding zero on
at least two OOD sets, in the same direction. Otherwise FAIL. All four (five) sets reported regardless.
