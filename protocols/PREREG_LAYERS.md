# Frozen: does the published layer-wise ID "hunchback" depend on ranks per class? (protocol 18)

Date frozen: 2026-09-13. Frozen before any computation below.

## Motivation

The most cited ID result (Ansuini et al. 2019) is layer-wise: TwoNN ID rises
in early layers and falls towards the output (the "hunchback"). It was measured
at about 2 images per class, rank 1 (n/m ≈ 1/2, inside the band). Corollary
`band` and protocols 11 and 16 say that terminal class collapse is read only
near n/m ∈ [1/2, 1). Below the band the estimate reads within-class geometry,
above it class-mean geometry.

## Networks, data, layers

- **Networks:** Ansuini et al.'s 13 torchvision architectures, all
  IMAGENET1K_V1: alexnet, vgg11/13/16/19, resnet18/34/50/101/152,
  densenet121/161/169.
- **Images:** ImageNet validation images (protocol 8 array), preprocessed as
  in protocol 1.
- **Layers** (input, then in depth order):
  - AlexNet: the three max-pools, fc6-ReLU, fc7-ReLU;
  - VGG: the five max-pools, fc6-ReLU, fc7-ReLU;
  - ResNet: stem max-pool, layer1–4 outputs, global average pool;
  - DenseNet: pool0, transition1–3, final ReLU(norm5) global-average-pooled.

  The last layer listed is the last hidden layer.
- **Activations:** flattened. If the flattened size exceeds 50,000, apply
  non-overlapping average pooling with the smallest integer stride s such that
  C·⌈H/s⌉·⌈W/s⌉ ≤ 50,000. This is a deviation from the published protocol,
  needed for memory.
- **Distances:** float64.

## Designs (class-stratified, seed 20260923, 3 draws each, duplicate mask as in protocol 13)

- **P (published-like):** 1,000 classes × m = 2 (S = 2,000).
- **D (dense):** 100 fixed random classes × m = 20 (S = 2,000). The 100 classes are
  drawn with seed 20260923.

Ratio ID at n ∈ {1, 10, 80}. This gives:
- design P at n = 1, n/m = 1/2 (the **band**);
- design D at n = 1, n/m = 0.05 (**below** the band);
- design D at n = 10, n/m = 1/2 (**band**);
- design D at n = 80, n/m = 4 (**above** the band).

## Outcome per network × support

Terminal drop T = 1 − ID(last hidden) / max over layers of ID.

## Hypotheses

- **L1 (published hunchback reproduces at the published-like support).** At
  P n = 1: the maximum is at an intermediate layer (not input, not last), and
  T ≥ 0.3.
  - **Pass** if ≥ 11/13 networks.
- **L2 (terminal drop is band-specific).**
  - (a) T at D n = 10 (band) > T at D n = 80 (above band) in ≥ 11/13 networks.
  - (b) T at D n = 10 (band) > T at D n = 1 (below band) in ≥ 11/13 networks.
  - **Pass** if both hold.
- **L3 (published conclusion changes with support).** At D n = 80, the
  hunchback criterion of L1 (intermediate max and T ≥ 0.3) fails in ≥ 7/13
  networks.
- **Primary: L2.**
- **Descriptive:** full profiles; the layer of the maximum per support; a
  matched-sample-size comparison of P n = 1 with D n = 10 (both n/m = 1/2).

## Integrity

- Scripts are committed before running.
- A one-network smoke test checks shapes only.
- New output directories only.
