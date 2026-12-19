# PREREG_SCALE_CONTROL — the scale control (item S0 of vE6_feedback)

Frozen: `Fri Sep 25 12:21:05 BST 2026` (output of `date`; UTC `Fri Sep 25 11:21:05 UTC 2026`).

Written before any partial correlation of the estimate with error given parameter count was computed or
looked at. Nothing below is changed after this timestamp; any deviation is reported as a deviation in
`paper_iclr/iclr_v_E6/data/scale/REPORT.md`.

Question. Is either branch of the sign flip (positive correlation of log d̂_n with log error at small n,
negative at large n) explained by network scale? Objection being answered: bigger networks have lower error
and a different estimate, so the correlation within families could be a parameter-count effect.

## Networks (two designs)

1. **Published design, 178 networks**: the torchvision (51), timm (72) and held-out timm (55) collections
   (`zoo` in {TV, TIMM, NP} of `P/exp0924/X5_primary_confirmatory/lineage_map.csv`).
   Estimate: `P/mechanism_nc2/fourarm.csv`, design `published`, arm `A`, column `id`, mean over the
   5 draws, then log (as in `iclr_v_E6/scripts/figE5_2.py` and `num_plateau.py`).
   Counts: **n = 1 and n = 80**.
2. **Stratified probe, 222 head-checked networks**, K = 100 classes, m = 20 images per class.
   Estimate: `P/mechanism_nc2/purity/pur_[0-9]*.csv`, design `strat_K100_m20`, column `dhat`, mean over
   the 5 draws, then log (as in `iclr_v_E6/scripts/num_scorecard.py`).
   Counts: **n = m/2 = 10 and n = 4m = 80**.

Error (both designs): 224-px matched top-5 error, `P/v77_new_work/err_audited.csv`, column `err5_matched`, log.

## Covariate

log parameter count (total trainable + non-trainable parameters of the ImageNet-1k model, classifier
included). Sources: torchvision weight metadata `meta["num_params"]`; timm by instantiating
`timm.create_model(name, pretrained=False)` and summing parameter sizes. Depth and width may be joined as
descriptive columns only; they enter no statistic below.

## Family map

The fine lineage map, column `lineage` of `P/exp0924/X5_primary_confirmatory/lineage_map.csv`. The same
column is the 18-family map of the within-family NC analysis (`iclr_v_E6/scripts/num_ncstats.py`) and of the
within-lineage scorecard row (`num_scorecard.py`). Only families with ≥ 3 members in the design's network
set enter:
- published design: 18 families, 83 networks;
- stratified probe: 18 families, 127 networks (same 18 family names; `resnet` has 52 members here
  because the R50 / FAM recipe networks are included).

## Statistic

Partial correlation of log d̂_n with log top-5 error given log parameter count:

(a) **pooled with family fixed effects** (primary): demean log d̂_n, log error and log parameter count within
    family (families with ≥ 3 members); regress the demeaned log d̂_n and demeaned log error each on the
    demeaned log parameter count; the statistic is the Pearson correlation of the two residual vectors
    (Frisch–Waugh; equals the partial correlation in the fixed-effects model).
(b) **within each family** (descriptive only): the same partial correlation inside each family separately.
    With 3 members a partial correlation given one covariate is ±1 by construction, and with a constant
    parameter count inside a family it is undefined; such entries are reported as such, not interpreted.

At n = 1 and n = 80 (published design) and at n = 10 and n = 80 (stratified probe).

Reported alongside for comparison (descriptive, not part of the criterion): the unadjusted within-family
correlation (same fixed effects, no parameter control) at the same counts with the same interval method;
r(log params, log error) and r(log params, log d̂_n), pooled over all networks of the design and within
families; the partial correlation given log parameter count without family effects over all networks of
the design.

## Interval

Family-clustered bootstrap: 2,000 resamples of the families with replacement (a family drawn twice enters as
two distinct families), statistic recomputed on each resample; 95% percentile interval.
RNG: `numpy.random.default_rng(20260925)`, one shared set of family draws per design for all counts and
statistics.

## Criterion

**PASS** iff, in the pooled fixed-effects model (a), both branches keep their sign — positive at n = 1 and at
n = m/2, negative at n = 80 and at n = 4m — with 95% intervals excluding zero, **on both designs** (all four
of: published n = 1 > 0, published n = 80 < 0, stratified n = 10 > 0, stratified n = 80 < 0, each interval
excluding zero). Otherwise **FAIL**.

## Main-text sentences (from vE6_feedback §5 S0)

- Pass → §2: "Within families and given parameter count, both branches keep their sign (partial r = … at one
  neighbour and … at eighty; Appendix C)."
- Fail → §2 (fall-back): "Within families, part of each branch's size tracks parameter count (Appendix C); the
  flip does not, because scale is the same covariate at both counts and cannot change a sign on the same
  networks."
- The second sentence goes into §2 whichever way the numbers fall.

## Outputs

`paper_iclr/iclr_v_E6/scripts/num_scale.py` →
`paper_iclr/iclr_v_E6/data/scale/{param_counts.csv, scale_results.csv, REPORT.md}` and
`paper_iclr/iclr_v_E6/numbers/vE6_scale.tex` (macros prefix `SC`).
