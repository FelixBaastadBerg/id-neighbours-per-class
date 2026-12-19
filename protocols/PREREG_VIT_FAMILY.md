# PREREG — Protocol 83: a second single-architecture recipe family (ViT/16)

Written 2026-09-19 late, BEFORE any feature of these networks was extracted. Asked for by reviewers A and B
of v49 ("a second single-architecture family ... would either make the reversal a property of representation
geometry or show it is family-specific").

## Population
All timm checkpoints of the ViT/16 architecture family at 224 px with an ImageNet-1k head and an entry in
timm's results-imagenet.csv: ViT-S/16 and ViT-B/16 backbones under the vit_*, deit_*, deit3_*, beit_* and
vit_base_patch16_clip_* names (22 models; pre-training data varies: in1k, in21k, in22k, LAION, OpenAI CLIP;
fine-tuned on in1k). Top-5 accuracy 94.1-97.8 (error 2.2-5.9%, a 2.7x band). One architecture family, many
training recipes and pre-training sources; this is the analogue of protocol 81 (ResNet-50 family, 30 nets).

## Design and outcome
Published design, five uniform validation draws of 2,000 images from 1,000 classes (VU draws), and the
stratified K=100, m=20 design; ranks 1..100 as in protocol 81. Pearson corr(log ID_n, log top-5 error)
across the family.

## Gates (frozen)
V1 (primary): the family reverses: corr > 0 at n = 1 and corr < 0 at some n >= 10 on the published design,
   both past the scan-corrected permutation threshold (p < 0.05), as in protocol 81.
V2 (secondary): the profile-NC2 and profile-hit relations flip sign near n = m on the stratified design.
V3 (descriptive): the same restricted to the 14 models fine-tuned or trained on in1k only (no external data).
Pre-declared reading: V1 pass -> the reversal is not specific to the ResNet family; V1 fail with corr < 0 at
every rank -> the positive branch is family-specific (as in the two self-trained populations); V1 fail with
corr > 0 at every rank -> the reversal is family-specific.

## OUTCOME (2026-09-19 (evening); vit_extract 47200572, vit_sweep 47203722, analyze_vit.py -> vit_analysis.txt)
N = 22, top-5 error 2.24-5.89% (2.63x). Published design (5 validation draws): corr(log ID_n, log err) = +0.30 (n=1),
+0.31, +0.30, +0.21, +0.06 (n=7), -0.14 (10), -0.32, -0.41, -0.49, -0.53, -0.55 (50), -0.55, -0.53, -0.47 (100).
V1: r(1) = +0.30, scan-corrected p = 0.31 -> the positive branch is NOT past threshold; most negative r = -0.55 at
n = 50, p = 0.019 -> the negative branch is. V1 FAILS as frozen (both signs required); the sign pattern is the
reversal's. Every draw individually: +0.28..+0.33 -> -0.43..-0.51.
V2 (stratified m=20): ID-error +0.32 (n=1) -> -0.59 (n=80); profile-NC2 +0.69 (n/m=1/4), +0.40 (1/2) -> -0.65 (1),
-0.86 (2), -0.71 (4): PASS.
V3 (in1k-only, N=10): negative at every rank (-0.19 at n=1, -0.71 at n=10..30): no positive branch, like the
ResNet-50-D subfamily.
Reading (pre-declared): neither clean case. The family shows the descent and the cross-class window's negative
branch and geometry flip; the positive branch, which is what the published result rests on, is weak and not
significant here and absent in the in1k-only subset.

## Post hoc (2026-09-19 (evening)): within pre-training source
r(external-data indicator, log err) = -0.80 (12 external, 10 in1k-only). Partial corr(log ID_n, err | source): n=1 +0.18,
n=3 0.00, n=10 -0.74, n=30 -0.74, n=50 -0.62, n=100 -0.20. External-data members only (N=12): +0.43 (n=1) -> -0.78 (n=10);
in1k-only (N=10): -0.19 -> -0.71. The negative branch is within-source; the positive branch is confined to the
external-pretraining members and is not significant.
