# Intrinsic Dimension Measures Within-Class Structure Below the Class Size and Class-Mean Geometry Above It

Felix Baastad Berg, Ulrik Unneberg, Shiyi Wang, Benjamin Adric Dunn  
**ICLR 2027**

[Paper (OpenReview)](https://openreview.net/forum?id=xmEZg1Pn0Q) · arXiv: *link to follow* · [Citation](#citation)

Code, recorded measurements and pre-registration protocols for the paper. Every number in the paper can be
regenerated from this repository in about two minutes on a laptop, without a GPU.

## Summary

Nearest-neighbour estimates of intrinsic dimension are used to argue that networks compress their representations
during training and that lower dimension goes with better generalisation. On labelled data, the number of neighbours
the estimator uses, compared with the number of images per class, decides which geometry the estimate measures.
With few neighbours per class it measures the shape of each class. With many, it measures how the class means are
laid out. The two relate to error in opposite directions.

<p align="center"><img src="assets/figure1.png" width="760" alt="Figure 1 of the paper"></p>

*Figure 1. (A–C) A query, its n-th (solid) and 2n-th (dashed) nearest neighbours as the neighbour count grows past
the class size. (D) Correlation between estimated dimension and log top-5 error on 222 ImageNet classifiers, against
neighbours per class, for the full estimate and for the estimator run on the within-class residuals only or on the
class means only.*

On 178 ImageNet classifiers, changing only the neighbour count turns the published correlation between dimension and
error from +0.80 at one neighbour to −0.66 at 80, on the same networks and images. The paper proposes a simple check:
compute the estimate at half and at four times the class size, and report which geometry a conclusion rests on.
`tool/read_id.py` implements it.

## Quick start: check your own features

```bash
pip install -r requirements.txt          # numpy, scipy, pandas, matplotlib; Python 3.10 or later
python tool/test_read_id.py              # checks Corollary 1 and the identity of Theorem 1 on synthetic data
```

Given features `X` of shape `(N, D)` and integer labels `y`:

```bash
python tool/read_id.py features.npy labels.npy --ranks 5 80
```

or from Python:

```python
import sys; sys.path.insert(0, "tool")
from read_id import read_id

res = read_id(X, y, ranks=[m // 2, 4 * m])   # m = images per class
# res["dhat"]      full estimate at each neighbour count n
# res["dhat_res"]  the estimator on the within-class residuals only (defined for 2n <= m - 1)
# res["dhat_cen"]  the estimator on the class means only (defined for n >= m)
# res["P_n"], res["P_2n"]  share of queries whose n-th / 2n-th neighbour is a classmate
```

The full estimate tracks the residuals-only estimate below about half the class size and the class-means-only
estimate from about twice the class size. Whichever it tracks tells you which geometry your number measures
(Section 4.3 of the paper).

## Reproducing the paper's numbers

```bash
python manifest.py            # ~2 min: reads data/ and writes every number macro of the paper to numbers/macros.tex
python revision_numbers.py    # the nine numbers added in the revised paper, to numbers/revision.tex
python figE_4.py              # Table 22 and Figure 8 (Appendix E), into figures/
```

`numbers/macros.tex` as shipped is the output of `manifest.py`, so a re-run should produce an identical file.
Together the two scripts regenerate all 779 number macros used in the paper. The values that are copied from
verification records rather than computed (197 macros) are in a marked block at the end of `numbers/macros.tex`.
They are read from `data/copied_values.csv`. Appendix B.6 of the paper describes the split.

The analysis scripts are embedded in `manifest.py` and `figE_4.py`. These write the scripts and a copy of `data/` into
a temporary folder and run them there. Nothing outside this repository is read. Figures other than Figure 8 are not
redrawn: the numbers they print are in `numbers/macros.tex`, and the values they plot are in `data/`.

| in the paper | here |
|---|---|
| Table 1, Figure 3, Tables 17, 24, 25 | `numbers/macros.tex` (main-manifest block); `data/imagenet/` (`mech/`: residuals-only and class-means-only estimates; `sweeps/`) |
| Section 1 and Table 1: shell occupancies; Section 2: range of the crossing | `numbers/revision.tex`; `data/imagenet/occupancy_shells.csv`, `data/imagenet/grid_crossings.csv` |
| Table 2 | `data/ansuini_support/` (the published design) |
| Table 3, Figure 1, Tables 14, 15, 20 | `numbers/macros.tex` (main manifest, rounded values, copied block); `data/imagenet/` |
| Table 4 | notation only |
| Table 5 | `numbers/macros.tex` (within-class contraction); `data/imagenet/contraction.csv` |
| Tables 6, 7 | `data/models.csv`; `numbers/macros.tex` (cohorts, main manifest) |
| Tables 8, 10, 26, Figure 5 | `numbers/macros.tex` (cohorts and confounds, main manifest); `data/analysis/`, `data/errors/`, `data/imagenet/traj_csv/` (layers and language models) |
| Table 9 | `numbers/macros.tex` (copied block); `data/confirmatory/primary_confirmatory/` |
| Tables 11, 29 | `numbers/macros.tex` (decomposition and reflection, tests of the reversal); `data/shapley/`, `data/readouts/roadmap/` |
| Table 12 | `numbers/macros.tex` (network scale); `data/imagenet/fourarm.csv`, `data/imagenet/purity/` |
| Table 13 | `numbers/macros.tex` (shifted test sets) |
| Table 16 | `numbers/macros.tex` (collapse statistics, within-run reversal); `data/analysis/data/ncruns/` |
| Tables 18, 19, Figure 9 | `numbers/macros.tex` (main manifest; readouts, continuation, significance, reversal and verification tests); `data/continuation/`, `data/significance/`, `data/reversal_tests/`, `data/verification/` |
| Table 21 | `numbers/macros.tex` (tests block); `data/readouts/hrace/` |
| Table 22, Figure 8 | `figE_4.py`; `data/trajectory/surrogate/` |
| Table 23, Figure 4 | `data/trajectory/` (distance interventions, surrogate); `numbers/macros.tex` (copied block) |
| Table 27 | values of the cited studies |
| Table 28 | `numbers/macros.tex` (copied block) |
| Table 30 | `numbers/macros.tex` (reflection); `data/readouts/followup/`, `data/readouts/hrace/` |
| Table 31 (ledger) | `protocols/ledger.csv` and the protocol files it names in `protocols/` |
| Figures 2, 6, 7 | `numbers/macros.tex`; `data/imagenet/` (curves per network and probe), `data/confirmatory/` |
| one image per class, near-duplicate classes, band additivity (Appendices A, D, H) | `numbers/macros.tex` (their blocks); `data/analysis/data/`, `data/confirmatory/blur_intervention/`, `data/readouts/` |
| copied values | `data/copied_values.csv`, read by `manifest.py` |
| Appendix B.2 | `extract_features.py`; `data/models.csv` (identifier, weight source, head-check result, probe seeds) |
| Corollary 1, Theorem 1 | `tool/read_id.py`, `tool/test_read_id.py` |

## Repository layout

```
manifest.py            regenerates numbers/macros.tex from data/ (analysis scripts embedded)
revision_numbers.py    regenerates numbers/revision.tex (numbers added in the revision)
figE_4.py              Table 22 and Figure 8
extract_features.py    feature extraction from public checkpoints (Appendix B.2)
tool/read_id.py        the two-count check: full, residuals-only and class-means-only estimates
tool/test_read_id.py   numerical checks of Corollary 1 and Theorem 1
data/                  recorded per-network measurements (CSV, NPZ)
numbers/               the paper's number macros, as written by the two scripts
protocols/             pre-registration protocols and the ledger (Appendix H)
assets/                figures for this README
```

## Features and checkpoints

Features and checkpoints are not included. Every pretrained checkpoint is public, and `data/models.csv` gives its
torchvision weight name, timm model name or Hugging Face repository. The images are the ImageNet-1k validation set
and the CIFAR-100 test set. To extract the features a measurement was computed from, use the seeds listed in
`data/models.csv`:

```bash
pip install torch torchvision timm pillow
python extract_features.py --model timm:<name> --images <imagenet-val-folder> --classes 100 --per-class 20 --seed <seed>
```

The checkpoints of our own CIFAR-100 training runs are not included. Their recorded measurements are in `data/`.

## Pre-registration

`protocols/ledger.csv` has one row per pre-registered rule: the rule, the date it was recorded, the protocol file that
fixed it and the outcome, including the rules that failed. Appendix H of the paper lists the same entries. The
protocol files are unchanged, except that cluster paths in them are replaced by the placeholders `<cluster>`,
`<scratch>` and `<notes>`.

## Citation

```bibtex
@inproceedings{berg2027intrinsic,
  title     = {Intrinsic Dimension Measures Within-Class Structure Below the Class Size and Class-Mean Geometry Above It},
  author    = {Berg, Felix Baastad and Unneberg, Ulrik and Wang, Shiyi and Dunn, Benjamin Adric},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2027},
  url       = {https://openreview.net/forum?id=xmEZg1Pn0Q}
}
```

## License

The code is released under the MIT License (see `LICENSE`). The recorded measurements in `data/` and the protocol
files in `protocols/` are released under CC BY 4.0. The pretrained checkpoints and image datasets they were computed
from keep their own licences.
