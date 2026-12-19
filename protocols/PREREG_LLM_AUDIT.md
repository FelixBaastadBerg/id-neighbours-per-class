# Frozen: does the layer an ID-peak rule selects in language models depend on the support, and does it matter for probes? (protocol 47)

Date frozen: 2026-09-16. Frozen before any hidden state is extracted for this
protocol. A smoke run (Pythia-160M, reduced sizes) checks only that the pipeline
executes; no ID or probe value from it is inspected.

**Published claim (Cheng et al., ICLR 2025, arXiv 2405.15471).**
- Language transformers show a mid-layer ID peak.
- Their ID is GRIDE with a scale chosen at a plateau, typically k = 32, on 10,000
  unlabelled 20-token sequences, using last-token residual-stream
  representations.
- Probe and transfer accuracy (e.g. IMDb sentiment) converge within the peak, so
  the peak marks the abstraction phase.

**Our account.** On class-structured text, an ID profile's shape and peak depend on
the ranks read per class.

## Models (loaded offline; any that fail are dropped and listed)

EleutherAI Pythia-160M, 410M, 1.4B, 2.8B and 6.9B (deduped); allenai OLMo-1B-hf
and OLMo-7B-hf. All run in bf16, with hidden states kept in float32.

## Data (downloaded 2026-09-16 to <scratch>/textdata)

- **pub:** 10,000 distinct 20-token windows from WikiText-103 (train shard 0),
  one window per paragraph of ≥ 40 words.
- **topic:** DBpedia-14 test set, m = 300 per class (14 classes, 4,200 texts; title
  plus content, max 128 tokens).
- **imdb:** IMDb train set, 1,000 per class (max 256 tokens).
- All draws use seed 20261015.

## Per layer (hidden_states[1..L], last token; left padding)

- **Published support:** GRIDE MLE at n1 = 16, n2 = 32, on pub.
- **Topic, ranks per class:** GRIDE MLE at n1 ∈ {1, 150, 600} (n/m ≈ 0.003, ½, 2),
  plus the TwoNN fit (10% discard) at n = 1.
- **Probes:**
  - Multinomial logistic regression on standardised features.
  - Stratified 80/20 split (seed 20261014), AdamW with lr 1e-3 and weight decay
    1e-3, 60 epochs, batch 512.
  - Topic probe accuracy and IMDb probe accuracy.

## Selection rule (operationalising "the ID peak")

For profile s, ℓ*_s is the argmax of ID over layers with relative depth in
[0.1, 0.9]. The loss is L_s = max-layer probe accuracy − accuracy at ℓ*_s, in
points.

## Hypotheses (7 models, or however many load)

- **F1 (published claim, at its support).** L_pub for the IMDb probe is ≤ 2 points
  in ≥ 5 of 7 models.
- **F2 (primary; support dependence).** On topic, |ℓ*_{g1} − ℓ*_{g150}| > 0.1
  relative depth in ≥ 4 of 7 models.
- **F3 (primary; consequence).** For the topic probe, L_{g150} < L_pub in more
  models than the reverse, with a one-sided Wilcoxon signed-rank p < 0.05 on
  L_pub − L_{g150}.
- **Descriptive.**
  - Every profile and both probe curves.
  - r(ID profile, topic probe accuracy) across layers per support.
  - The same losses for g600 and the TwoNN fit.
