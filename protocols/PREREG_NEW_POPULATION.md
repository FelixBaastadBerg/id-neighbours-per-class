# PREREG_NEW_POPULATION (protocol 63): where the sign changes, in a population no fit has seen

Frozen 2026-09-16, before any feature of the new population is extracted or any of its
correlations is computed.

## Why

Every test of where the across-network ID--error correlation changes sign (protocols 13, 22,
23, 54, 57, 60, 61, 62) used networks from TV, TIMM or R50, and several re-analysed data
already seen. Protocol 62 split: our crossing law $n^\dagger\propto mK^{0.30}$ beat ranks per
class when fitted on disjoint class counts and lost when fitted on other populations. A post
hoc decomposition suggested that loss came from calibration level differing between
populations rather than from the $K$ term. A blind reviewer's single recommended change is a
frozen, out-of-population, prospective test with the calibration rule fixed in advance. This
is that test.

## Population NP (selection rule uses model names and parameter counts only)

From timm's `results-imagenet.csv`, apply protocol 6's eligibility filter unchanged:
ImageNet-1k-only tag, 224-pixel result, not distilled, not a torchvision architecture,
pretrained weights available in timm. Group eligible models by family exactly as protocol 6
does. Exclude the 139 networks already used (TV, TIMM, R50). In each family, take the smallest
remaining model by parameter count (ties broken by name).

At freezing, 55 families qualify (1.1--40.2M parameters). The selection script
(`np_select.py`) and its output (`np_selection.json`) are committed before extraction. Networks
that fail to download or extract are dropped and listed. If fewer than 40 remain, we report the
protocol as underpowered and still score the gates.

Outcome: top-5 error from the same `results-imagenet.csv`, as for TIMM.

Stated limitations, before the outcome: NP shares architecture families with TIMM (its networks
are different, smaller members of those families); its networks are smaller than TIMM's; it uses
the same validation images and the same class subsets as protocol 57.

## Measurement

Identical to protocol 57: `rankrad_ext_compute.py` logic, $m\in\{5,20,40\}$,
$K\in\{100,1000\}$, the same 100-class subset (seed 20260918), arm A
($\beta\in\{-3,-1.5,0,1.5,3\}$) and arm B ($\gamma\in\{0.6,1,1.6\}$), 5 draws, the same rank
grid, and the same duplicate-removal mask (built from the protocol-57 reference features,
`feats_val/alexnet__V.npy`), so NP is measured on exactly the images protocol 57 used.

## Crossing and entrants

The crossing $n^\dagger$ is located exactly as in protocols 57 and 60--62 (first interpolated
change from positive to non-positive of the across-network correlation between ID and log
top-5 error; at least 5 networks per cell). Five entrants, each with one calibration constant:

- **ranks per class**: $n^\dagger=c\,m$
- **absolute rank**: $n^\dagger=c$
- **radius**: $n^\dagger$ where the median normalised radius reaches a constant
- **class exhaustion**: $n^\dagger$ where the median same-class count consumed reaches a constant
- **crossing law**: $n^\dagger=c\,m\,K^{0.30}$, exponent fixed at 0.30 and **not refitted** on NP

## Arms

- **Arm L (primary; level in population).** Each entrant's constant is fitted on NP's arm-A
  unbiased cells (up to six). Entrants are scored on NP's perturbed schemes of both arms;
  unbiased schemes are not scored, so no scored cell was used for calibration.
- **Arm T (transport).** Each entrant's constant is fitted by pooling the arm-A unbiased cells of
  TV, TIMM and R50 from protocol 57's table. Entrants are scored on every NP scheme.

In each arm the scored subset is the cells in which every entrant produces a prediction.

## Frozen decisions

- **Q0 (precondition).** In NP, the correlation is positive at $n\approx m/2$ and a crossing
  exists in at least 4 of the 6 unbiased $(m,K)$ cells. If Q0 fails, Q1 and Q2 are reported as
  not scoreable, not as failures.
- **Q1 (primary, arm L).** The crossing law beats ranks per class by more than 0.05 in median
  $|\log(\text{predicted}/\text{observed})|$.
- **Q2 (arm L).** Ranks per class beat absolute rank, radius and class exhaustion, each by more
  than 0.05 in median $|\log|$ error.
- **Q3 (arm T, reported with a stated bar).** Which entrants reach median $|\log|$ error at most
  0.35. No title consequence.

## Consequences, fixed now

- **Q1 passes:** the title keeps both variables, and the abstract states that the $K$ term held
  in a new population once the calibration level was set there.
- **Q1 fails (with Q0 passed):** the title drops "and the Number of Classes", and the abstract
  describes the $K$ term as holding in sample and on disjoint class counts only. Protocols 61
  and 62 committed to a two-variable title before a test of this kind existed; we record now,
  before seeing any outcome, that this stricter test supersedes that commitment.
- **Q2 fails against any rival:** the claim that ranks per class predict the crossing better
  than that rival is withdrawn from the abstract and main text.
- **Arm T** is reported whatever the outcome.

The analysis script will be dry-run on smoke output before the full run, and must refuse to
score a run with no defined cells.

---

## Execution log

**2026-09-17. All frozen gates pass.** 55 of 55 networks extracted; measurement identical to
protocol 57.

- **Q0 PASS (6/6).** NP is positive at $m/2$ and has a crossing in every unbiased cell. The
  crossing sits at 7.5, 31.2, 63.1 ($K=100$; $m=5,20,40$) and 15.1, 61.6, 123.1 ($K=1000$), i.e.
  1.50--1.58 ranks per class with 100 classes and 3.02--3.08 with 1,000.
- **Q1 PASS (primary).** Arm L, 15 perturbed cells with every entrant defined: crossing law 0.032,
  ranks per class 0.316 (margin 0.284); the law is closer in 15/15.
- **Q2 PASS.** Ranks per class beat absolute rank (0.597), radius (0.630) and class exhaustion
  (1.650) by more than 0.05 each.
- **Q3.** Arm T, 23 of 48 cells fully defined: ranks per class 0.042, crossing law 0.339, absolute
  rank 0.900, radius 0.563, exhaustion 1.638. Both ranks per class and the law are under the 0.35
  bar.

**Consequence, as frozen:** the title keeps both variables, and the abstract states that the $K$
term held in a new population once the calibration level was set there.

**Post hoc checks (not gated, no consequence).** Arm T's fully defined subset is unbalanced: 16
cells with $K=100$ and 7 with $K=1000$. There the transported ranks-per-class constant fits $K=100$
(0.019) and misses $K=1000$ (0.669). On all 48 arm-T cells, where the law and ranks per class always
predict, the law scores 0.323 against 0.412, and its error is flat across class counts (0.318 at
$K=100$, 0.323 at $K=1000$): the $K$ dependence transfers, but the level does not. Arm L on all 36
perturbed cells: law 0.037 against ranks per class 0.360, closer in 35/36.

---

## Amendment after the outcome, 2026-09-17: title narrowed

Q1 passed, and the frozen consequence was that the title keeps both variables. A blind reviewer
then made a conceptual objection that we accept: the number of classes moves *where the
across-network correlation with error changes sign*, which is a property of a population of
networks, whereas the title's clause is about *what an individual estimate measures*. We therefore
narrow the title to ranks per class and report the $K$ result in the abstract and Section 4.

Two further points, both post hoc. First, the primary arm calibrates each entrant on the same
$(m,K)$ cells whose perturbed versions it scores, and the perturbations barely move the crossing; a
predictor that keeps each cell's unbiased crossing scores 0.029 on the 15 scored cells (0.033 on
all 36), against the law's 0.032. The law's real content in this test is the ratio across class
counts: 2.000, 1.974 and 1.952 at $m=5,20,40$ against $10^{0.30}\approx1.995$. Second, protocols
13, 22 and 23 located the crossing at the first negative grid rank above $m/2$, while this protocol
interpolates, as protocols 54 and 57--62 did.

This narrows a claim after a favourable outcome, not after a failure. We record it here rather than
change the title silently, because a pre-committed consequence is being overridden.
