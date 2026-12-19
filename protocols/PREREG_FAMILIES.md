# Frozen: two further single-architecture families (protocol 86)
Frozen 2026-09-19 (late evening), before any feature of these checkpoints was read.
Population: all timm ImageNet-1k checkpoints of (deep) resnet101 + resnet152 and (basic) resnet18 + resnet34
(fam_selection.json; top-5 error from timm's results-imagenet.csv). Two families, ~14 networks each.
Features: penultimate layer on the 50,000 validation images (np_extract.py, as for NP and the ViT family).
Designs: published (five uniform draws of 2,000 validation images, VU_idx), stratified K=100 m=20 (seed 20260919).
Statistic: Pearson correlation across networks between log ratio-ID at rank n and log top-5 error; scan-corrected
permutation threshold (max over ranks, 2,000 permutations, alpha = 0.05, one-sided per branch), as in protocol 83.
Primary rules (published design, mean over draws):
- F1: positive branch: corr > 0 at rank 1 and past the scan-corrected threshold, in >= 1 of 2 families.
- F2: negative branch: corr < 0 at rank >= 30 and past the threshold, in >= 1 of 2 families.
- Pass = F1 and F2 in the SAME family.
Secondary: S1: the profile-geometry flip (corr(profile, NC2 deviation) positive in the band and <= -0.5 beyond
the class on the stratified design) in both families.
Reported regardless: all correlations, intervals, per-family; no other analysis before scoring.
