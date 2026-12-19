# Frozen: which layer does an ID-based layer-selection rule pick in modern vision transformers, and how good is it? (protocol 48)

Date frozen: 2026-09-16. Frozen before any feature extraction for this protocol.
A smoke run (2 models, 600 images) checks only that the pipeline executes; no ID
or probe value from it is inspected.

**Motivation.** v18 reviews A and B ask for a prospective, consequential audit on
modern models. Protocol 46 covered only two iGPT models. Here the published
layer-selection rule of Valeriani et al. (2023), and its support-matched variants,
are applied prospectively to about 30 cached modern encoders and scored by
per-layer linear probes.

## Data

`iclr_vision/data/W_x.npy`: 30,000 ImageNet training crops (224×224 uint8),
100 classes × 300 images (m = 300), frozen in protocol 5 (seed 20260913).

## Models

Every cached timm ViT-family encoder with at least 12 blocks:
- DINOv2 S/B/L, plus reg4 variants;
- DINO S/B;
- MAE B/L/H;
- CLIP ViT-B/16 (openai, laion2b, laion400m, datacompxl, dfn2b, metaclip_400m,
  metaclip_2pt5b);
- CLIP ViT-L/14 (openai, laion2b, datacompxl, dfn2b);
- SigLIP B/16 (webli, gap), SigLIP L/16-256, SigLIP so400m;
- EVA-02 T/S/B/L (mim_in22k);
- DeiT3-M;
- ViT-B augreg2 in21k→in1k.

Models that fail to load offline are dropped and listed.

## Features

- Output of each block, mean over all tokens (prefix tokens included), as for
  sequence average pooling.
- Inputs are the uint8 crops, bicubic-resized to 224 (256 for SigLIP-L/16-256) and
  normalised with each model's mean and std.
- Models with a different default image size are created with
  `img_size=224` (256), which resamples positional embeddings. Compute is bf16;
  features are float32.

## Per block (all 30,000 points)

- **pub:** TwoNN fit (10% discard, linear fit through the origin), as in DADApy.
- **g1, g150, g600:** GRIDE maximum likelihood with n2 = 2·n1 (n/m ≈ 0.003, ½, 2).
- **probe:**
  - split: stratified 80/20 (seed 20261014);
  - standardised inputs; multinomial logistic regression;
  - optimiser: AdamW, lr 1e-3, weight decay 1e-4, 40 epochs, batch 1024;
  - outcome: test top-1.

## Selection rule

For estimator s, ℓ*_s = argmin of ID over blocks after the global ID maximum
with relative depth ≤ 0.8. If there is no such block, use the argmin over relative
depth in [0.2, 0.8].

Per model, the loss L_s = max-block probe accuracy − accuracy at ℓ*_s (points).

## Hypotheses (paired over models)

- **E1 (primary).** L_g150 < L_pub in more models than the reverse, with a
  one-sided Wilcoxon signed-rank p < 0.05 on L_pub − L_g150.
- **E2 (primary).** L_g150 < L_g600 in more models than the reverse, with a
  one-sided Wilcoxon p < 0.05 on L_g600 − L_g150.
- **E3.** Median L_pub ≥ 2 points: the published rule costs a practically relevant
  amount.
- **Descriptive.** Distributions of L_s; per-family results; the fraction of models
  whose selected block differs between pub and g150 by > 0.1 relative depth.
