# PREREG — Protocol 70: is the reversal a zoo-composition artefact?

Written 2026-09-19 BEFORE any correlation was computed on accuracy-restricted subsets.
Motivated by three independent cold reviewers of v44, who all flagged that two populations
we trained ourselves (protocol 67, 42 nets; protocol 32, 66 CIFAR-100 nets) never reverse
at any rank, while the two public zoos do. Reviewer 2's alternative explanation, stated
verbatim: "the reversal may be a property of the accuracy and architecture spread of public
zoos, not of rank semantics."

## Claim under test
H0 (confound): the sign reversal of corr(log d-hat_n, log err5) across networks requires a
wide spread of network accuracy. Restricted to a narrow accuracy band, the reversal vanishes.
H1 (ours): the reversal is a property of the support n/m and survives accuracy restriction.

## Data (fixed, already computed, not recomputed here)
`ansuini_support/ext_compute/sweeps_val.csv`, rows with set == "VU" (real validation
features, no surrogate). 139 networks: 51 torchvision (err5 3.13-20.93) and 88 timm
(err5 2.73-13.53). Ranks n in {1,2,3,5,7,10,15,20,30,50,70,100}; 5 draws per (model, rank),
averaged to one ID per model per rank before correlating. Errors: published top-5.

## Statistic
r(n) = Pearson corr across networks of (log ID at rank n) against (log err5), per population.
Low rank n_lo = 1 (the published support). High rank n_hi = 70.

## Accuracy restriction (the manipulation)
Order networks by err5. A band is a contiguous window in err5. Two preregistered bands:
 - B1 "interquartile": networks with err5 in [Q25, Q75] of that population.
 - B2 "narrowest-20": the contiguous window of exactly 20 networks with the smallest
   max/min err5 ratio.
Both computed per population, independently.

## PRIMARY GATE (scored first, before anything else is looked at)
For EACH of the two populations, on band B1:
  PASS iff  r(n_lo) > 0  AND  r(n_hi) < 0  AND both have permutation p < 0.05
  (10,000 label shuffles of err5 across networks within the band; two-sided; the p-value
   for r(n_hi) uses the rank-scan correction already used elsewhere: the null is the
   distribution of min_n r(n) over the 12 ranks).
Overall PASS requires BOTH populations to pass. Any other outcome is a FAIL and is reported
as a FAIL: H0 is then not excluded and the zoo-composition confound stands.

## SECONDARY (reported whatever the primary does, not used to rescue it)
 S1. Same gate on band B2.
 S2. r(n_lo) and r(n_hi) as a function of band width: sliding windows of 20 networks across
     the err5 order; report the reversal magnitude r(n_lo) - r(n_hi) against window width.
     A monotone increase with width supports H0 even if the primary passes.
 S3. The same two statistics with err5 spread held fixed but architecture family restricted
     to one family, where any family has >= 15 networks.
 S4. Report the err5 max/min ratio of B1 and B2 against that of the two self-trained zoos,
     so the comparison reviewer 2 asked for is explicit.

## Pre-committed interpretation
 - Primary PASS: the reversal is not explained by accuracy spread; protocols 67/32 must be
   explained some other way, and we say so in the main text.
 - Primary FAIL: we restate the thesis in the abstract and Section 3 as conditional on zoo
   heterogeneity, and the paper's central claim is narrowed accordingly.
No post-hoc band is permitted to replace B1. If B1 has fewer than 15 networks in a
population, that population is scored FAIL for insufficient power and this is reported.
