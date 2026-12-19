# X5: one primary confirmatory test of the reversal, with multiplicity control and a within-lineage version

Written 2026-09-24, before any statistic below was computed by this experiment.

## What was already known (not blind)
- The raw per-zoo correlations on the published design are already in the project:
  TV +0.864 -> -0.666, TIMM +0.813 -> -0.582, NP +0.764 -> -0.706 (family_bootstrap.csv, fig_reversal.py).
  Pooled 178 +0.798 -> -0.663; pooled 222 (origdesign_222, one draw) +0.788 -> -0.686.
- So test (A) below is confirmatory only in the sense of formal inference (a declared statistic, a declared
  null, a declared multiplicity correction). It is not a blind replication; the data have been seen.
- Not known before this protocol: any within-lineage (fixed-effects) correlation, any within-lineage
  permutation null, any lineage-clustered CI with the lineage rule below. `grep` of REVIEW_LOG.md for
  "within-lineage", "fixed effect", "demean" returns nothing.

## Data (all local, all derived from the head-verified SOUND caches feats_val / feats_np_val / feats_fam_val)
- D1 (primary): `mechanism_nc2/fourarm.csv`, design=='published', arm=='A'. 194 networks, 5 draws of
  2,000 uniform validation images, ranks {1,2,3,5,7,10,15,20,30,40,50,70,80,100}.
  Zoo labels and errors copied from `rc_h1.py` / `fig_reversal.py`: err = top5_err, else torchvision
  `published_err5` from networks.json; zoo = NP if pop=='NP', TV if in networks.json, R50 if name starts
  'resnet50.', else TIMM.
- D2: `mechanism_nc2/fam_sweeps.csv` design=='published' (28 FAM networks, same 5 validation draws, same
  ranks) with errors from `overlap/fam_baselines.csv`. D1+D2 = five-draw published design on 222.
- D3: `mechanism_nc2/origdesign_222.csv` (one draw, n in {1,80}, L_eval; dhat = kappa_n / L_eval) with
  `err5_all.csv`: reproduces the known 222 macro.
- D4: `mechanism_nc2/purity/pur_[0-9]*.csv`, four designs (one_per_class, two_per_class, four_per_class,
  strat_K100_m20), 222 networks, 5 draws, ranks 1..80, errors `err5_all.csv`. Secondary / descriptive.
- Per-network statistic everywhere: x_n = log(mean over draws of dhat_n); y = log top-5 error
  (the paper's convention, reproducing family_bootstrap.csv).

## Test A (primary, per zoo TV 51, TIMM 72, NP 55; data D1)
- r_n = Pearson r(x_n, y) at each of the 14 ranks.
- Reversal statistic T = r_1 - r_80.
- Branch statistics: positive branch = r_1; negative branch = r_80 (ranks fixed in advance).
- Null: permute y across networks within the zoo, 10,000 permutations (numpy default_rng seed 20260924).
  Each permutation computes r_n at all 14 ranks.
- Scan-corrected p-values (valid even if the branch rank had been chosen after looking):
  p_+ = (1 + #{max_n r_n^perm >= r_1}) / 10001 ;  p_- = (1 + #{min_n r_n^perm <= r_80}) / 10001.
  T: p_T = (1 + #{T^perm >= T}) / 10001, and a scan-corrected version with
  T_scan^perm = max_n r_n^perm - min_n r_n^perm.
- Multiplicity: Holm over all six branch tests (3 zoos x 2 branches) as primary (stricter than the
  3-zoo Holm); Holm across 3 zoos per branch and for p_T also reported.
- Resolution: with 10,000 permutations the smallest attainable p is 1/10001 ~ 1.0e-4; Holm-6 of that is
  6.0e-4. p-values at the floor are reported as "<= 1.0e-4 (floor)".

## Test B (primary within-lineage; pooled 178 = TV+TIMM+NP on D1)
Lineage rule L1 (fine, "architecture name as published, version suffixes merged"), applied mechanically:
1. arch = model name before the first '.', with torchvision '@v2' removed, lowercase.
2. Drop a leading qualifier token among {tf_, legacy_, gc_, dm_, eca_ (before nfnet), ese_}.
3. base = leading run of letters [a-z]+ of arch; if that is 'wide', 'tiny' or 'inception', append the
   next '_' token (wide_resnet, tiny_vit, inception_next).
4. Merge version suffixes: a trailing 'v' that was followed by a digit is removed (ghostnetv2, mobilenetv1/v4,
   efficientnetv2, poolformerv2, mvitv2, fbnetv3 -> base name). Explicit aliases: fbnetc -> fbnet,
   seresnextaa -> seresnext, ecaresnetlight -> ecaresnet, res2net/res2next -> res2net,
   semnasnet -> mnasnet (MnasNet-A1 with SE), deit3 -> deit.
   Everything else stays distinct (resnet, resnext, wide_resnet, seresnet, seresnext, skresnet, skresnext,
   resnest, efficientnet vs efficientvit, ghostnet vs repghostnet, regnet vs haloregnetz, ...).
- Eligible lineages: >= 3 member networks in the cohort analysed. Non-eligible networks are dropped
  from the within-lineage analysis (they carry no within-lineage information under fixed effects).
- Within-lineage r_W(n): demean x_n and y within each eligible lineage; Pearson r of the demeaned values.
- Lineage-clustered bootstrap: 5,000 resamples of eligible lineages with replacement (whole lineages,
  pre-demeaned); percentile 95% CI. Seed 20260925.
- Within-lineage permutation null: permute y within each eligible lineage, 10,000 permutations;
  pointwise p at n=1 and n=80 and scan-corrected p (max / min over the 14 ranks). Seed 20260926.
- Also reported: between-lineage correlation (lineage means, all lineages with >= 1 member, weighted
  equally) at n=1 and n=80, to show how the pooled correlation splits.

## Secondary analyses (declared now, not part of pass/fail)
- Within-lineage per zoo, computed only where there are >= 4 eligible lineages and >= 15 eligible networks
  (expected: TV only; TIMM and NP are mostly one network per lineage).
- Pooled 222 five-draw (D1+D2) raw and within-lineage with lineage-clustered CI; pooled 178 and 222 raw
  with lineage-clustered bootstrap CI (all lineages as clusters, singletons included).
- D3 reproduction of 222 macro (+0.788 -> -0.686) with lineage-clustered CI.
- Sensitivity: (s1) eligibility >= 2 members; (s2) coarse clade rule L2 (five clades: ResNet-derived CNN,
  mobile/NAS CNN, other CNN, ViT-type transformer, MetaFormer/MLP/other token mixers; table in the script);
  (s3) swap the TIMM/NP error source to err5_all.csv (35 networks differ from fourarm's top5_err by
  0.4-0.9 pp; noticed while loading, before any outcome).
- D4 stratified designs: raw and within-lineage r at every rank for each of the four designs (222 nets).
- FAM frozen families (deep = resnet101/152 recipes, basic = resnet18/34 recipes, 14 each): raw r at every
  rank on the published design (D2, reproduces protocol 86) and on the D4 designs.

## Predictions (made now)
- A: r_1 > 0 and r_80 < 0 in all three zoos with scan-corrected p at the 1e-4 floor; T in [1.3, 1.6].
- B: pooled-178 within-lineage r_W(80) negative, about -0.3 to -0.6; r_W(1) positive, about +0.4 to +0.8.
  Main risk: the within-lineage error range is compressed, so r_W may be weaker than raw.
- TV within-lineage: same signs, wider CI. Between-lineage correlation also reverses.

## Pass criteria (pre-registered)
- PASS(A): Holm-adjusted p < 0.01 for BOTH branches (r_1 > 0 and r_80 < 0) in at least 2 of 3 zoos.
- PASS(B): pooled-178 within-lineage r_W(80) < 0 with the lineage-clustered 95% bootstrap CI excluding 0.
- Overall PASS = PASS(A) and PASS(B). Anything else is reported as a failure of that part.
