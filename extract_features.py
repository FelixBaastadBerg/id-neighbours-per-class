"""Last-layer features of an ImageNet classifier on a stratified probe of ImageNet validation images.

This script reproduces the feature-extraction hook of Appendix B.2 ("Features and their checks").  It is the
extraction code that produced the main feature cache, trimmed to one network and one probe per call.  The
torchvision spec table, the preprocessing, the layer read and the head check are copied from the original
scripts; only argument handling, the device choice and the output format are new.

What is read
    The input of the network's final linear classifier ("last-layer" or penultimate features), float32, one vector
    per image.
      * torchvision: the final ``nn.Linear`` (path given in SPEC below) is replaced by ``nn.Identity`` and the
        network's output is taken.  Pooling, flattening and anything else before that layer is the network's own.
      * timm: ``model.forward_head(model.forward_features(x), pre_logits=True)``, flattened, i.e. after the
        checkpoint's own global pooling and pre-logits block.

Preprocessing (main cache, ``--pipeline main``, the default)
    Each JPEG is opened with PIL and converted to RGB, its shorter side is resized to 256 pixels (bilinear, with
    the longer side rounded), and the central 224 x 224 crop is kept as uint8.  The crop is then divided by 255
    and normalised per channel: ImageNet mean/std for torchvision, the checkpoint's ``pretrained_cfg`` mean/std
    for timm.  The original applies this same 256/224 bilinear crop to every network; it does not use a timm
    checkpoint's own ``crop_pct``/interpolation or the resize size of torchvision's V2 weight transforms.  No
    mixed precision.

Re-extraction check (``--pipeline reextract``, torchvision only)
    The independent re-extraction listed in Table 7: the checkpoint's own ``weights.transforms()`` applied to
    the original JPEG, and a forward hook on the input of the last ``nn.Linear`` module of the network.  It was used
    as a check only.

Images and probe
    ``--images`` is the ImageNet-1k validation set in the one-folder-per-class layout (1,000 folders named by
    WordNet id).  Classes are indexed in sorted WordNet-id order, which is the torchvision/timm class order, and
    images are sorted by file name within each class.  The stratified probe is drawn with the original seeding
    scheme:

        rng = np.random.default_rng(seed)
        classes = np.sort(rng.choice(1000, K, replace=False))
        index = np.concatenate([rng.choice(images_of[c], m, replace=False) for c in classes])

    The paper's stratified probe uses K = 100, m = 20 and seed = 20261223 + s for draw s (written as
    20260923 + 300 + s in the original); data/models.csv lists the draws used.  No duplicate removal is applied to this probe.  The original extracted
    all 50,000 validation images and indexed the probe afterwards; in evaluation mode an image's features do not
    depend on the rest of its batch, so extracting only the probe gives the same vectors up to floating-point
    nondeterminism of the hardware.

Head check
    The checkpoint's own classifier head is applied to the extracted features and top-1/top-5 accuracy is scored
    against the labels.  A network is admitted only if this reproduces its published accuracy (Appendix B.2).  For
    torchvision the original computes it during extraction as ``f @ W.T + b`` with the saved head weights; for timm
    it applies ``model.get_classifier()`` to the stored features.  On a K x m probe the accuracy is a noisy
    estimate of the full-validation value.

Usage
    python extract_features.py --model torchvision:resnet50 --images IMAGENET_VAL --classes 100 --per-class 20 \\
        --seed 20261223 --out feats.npz
    Model names: ``torchvision:<arch>`` (IMAGENET1K_V1 weights) or ``torchvision:<arch>@v2`` (IMAGENET1K_V2), for the
    architectures in SPEC; ``timm:<name>`` with a pretrained timm tag, e.g. ``timm:resnet50.a1_in1k``.  Pretrained
    weights are fetched by torchvision/timm on first use.

Output (``.npz``)
    features (N, D) float32; labels (N,) ImageNet class index; probe_labels (N,) index 0..K-1 into ``classes``;
    classes (K,); index (N,) position in the sorted validation list; files (N,) ``wnid/filename``;
    head_top1, head_top5 (percent); published_acc1, published_acc5 (torchvision only, NaN otherwise); model;
    pipeline; seed.
"""
from __future__ import annotations

import argparse
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torchvision import models

RES = 224

# Network list and head paths, verbatim from the original extraction script.
SPEC = [
    ("alexnet", models.alexnet, models.AlexNet_Weights, "classifier.6"),
    ("vgg11", models.vgg11, models.VGG11_Weights, "classifier.6"),
    ("vgg13", models.vgg13, models.VGG13_Weights, "classifier.6"),
    ("vgg16", models.vgg16, models.VGG16_Weights, "classifier.6"),
    ("vgg19", models.vgg19, models.VGG19_Weights, "classifier.6"),
    ("resnet18", models.resnet18, models.ResNet18_Weights, "fc"),
    ("resnet34", models.resnet34, models.ResNet34_Weights, "fc"),
    ("resnet50", models.resnet50, models.ResNet50_Weights, "fc"),
    ("resnet101", models.resnet101, models.ResNet101_Weights, "fc"),
    ("resnet152", models.resnet152, models.ResNet152_Weights, "fc"),
    ("densenet121", models.densenet121, models.DenseNet121_Weights, "classifier"),
    ("densenet161", models.densenet161, models.DenseNet161_Weights, "classifier"),
    ("densenet169", models.densenet169, models.DenseNet169_Weights, "classifier"),
    ("mobilenet_v2", models.mobilenet_v2, models.MobileNet_V2_Weights, "classifier.1"),
    ("resnext50_32x4d", models.resnext50_32x4d, models.ResNeXt50_32X4D_Weights, "fc"),
    ("wide_resnet50_2", models.wide_resnet50_2, models.Wide_ResNet50_2_Weights, "fc"),
    ("shufflenet_v2_x1_0", models.shufflenet_v2_x1_0, models.ShuffleNet_V2_X1_0_Weights, "fc"),
    ("efficientnet_b0", models.efficientnet_b0, models.EfficientNet_B0_Weights, "classifier.1"),
    ("efficientnet_b3", models.efficientnet_b3, models.EfficientNet_B3_Weights, "classifier.1"),
    ("convnext_tiny", models.convnext_tiny, models.ConvNeXt_Tiny_Weights, "classifier.2"),
    ("convnext_small", models.convnext_small, models.ConvNeXt_Small_Weights, "classifier.2"),
    ("convnext_base", models.convnext_base, models.ConvNeXt_Base_Weights, "classifier.2"),
    ("vit_b_16", models.vit_b_16, models.ViT_B_16_Weights, "heads.head"),
    ("vit_b_32", models.vit_b_32, models.ViT_B_32_Weights, "heads.head"),
    ("vit_l_16", models.vit_l_16, models.ViT_L_16_Weights, "heads.head"),
    ("swin_t", models.swin_t, models.Swin_T_Weights, "head"),
    ("swin_b", models.swin_b, models.Swin_B_Weights, "head"),
    ("regnet_y_8gf", models.regnet_y_8gf, models.RegNet_Y_8GF_Weights, "fc"),
    ("resnext101_32x8d", models.resnext101_32x8d, models.ResNeXt101_32X8D_Weights, "fc"),
    ("wide_resnet101_2", models.wide_resnet101_2, models.Wide_ResNet101_2_Weights, "fc"),
    ("mobilenet_v3_large", models.mobilenet_v3_large, models.MobileNet_V3_Large_Weights, "classifier.3"),
    ("efficientnet_b1", models.efficientnet_b1, models.EfficientNet_B1_Weights, "classifier.1"),
    ("regnet_y_16gf", models.regnet_y_16gf, models.RegNet_Y_16GF_Weights, "fc"),
    ("regnet_y_32gf", models.regnet_y_32gf, models.RegNet_Y_32GF_Weights, "fc"),
    ("regnet_x_8gf", models.regnet_x_8gf, models.RegNet_X_8GF_Weights, "fc"),
    ("regnet_x_16gf", models.regnet_x_16gf, models.RegNet_X_16GF_Weights, "fc"),
]
V2_ARCHS = ["resnet50", "resnet101", "resnet152", "resnext50_32x4d", "resnext101_32x8d",
            "wide_resnet50_2", "wide_resnet101_2", "mobilenet_v2", "mobilenet_v3_large",
            "efficientnet_b1", "regnet_y_8gf", "regnet_y_16gf", "regnet_y_32gf",
            "regnet_x_8gf", "regnet_x_16gf"]

MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


# ----------------------------------------------------------------------------------------------- images and probe
def tf(path):
    """Standard evaluation crop, as decoded once into the uint8 image cache: shorter side 256, centre 224."""
    from PIL import Image
    img = Image.open(path)
    if img.mode != "RGB":
        img = img.convert("RGB")
    w, h = img.size
    s = 256 / min(w, h)
    img = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)
    w, h = img.size
    l, t = (w - RES) // 2, (h - RES) // 2
    return np.asarray(img.crop((l, t, l + RES, t + RES)), dtype=np.uint8)


def list_val(val):
    """All validation images in class-folder order: sorted WordNet ids, files sorted by name within a class."""
    synsets = sorted(p.name for p in val.iterdir() if p.is_dir())
    assert len(synsets) == 1000, f"expected 1000 class folders, found {len(synsets)}"
    items = [(val / s / f.name, ci) for ci, s in enumerate(synsets) for f in sorted((val / s).iterdir())]
    return synsets, items


def stratified_probe(y_all, K, m, seed):
    """K classes, m distinct images each; the seeding scheme of the stratified probe."""
    byc = {c: np.where(y_all == c)[0] for c in range(1000)}
    rng = np.random.default_rng(seed)
    cls = np.sort(rng.choice(1000, K, replace=False))
    idx = np.concatenate([rng.choice(byc[c], m, replace=False) for c in cls])
    return cls, idx


def decode(paths, workers):
    X = np.empty((len(paths), RES, RES, 3), dtype=np.uint8)
    with Pool(workers) as pool:
        for i, im in enumerate(pool.imap(tf, [str(p) for p in paths], chunksize=64)):
            X[i] = im
    return X


# ----------------------------------------------------------------------------------------------- torchvision
def _walk(model, path, new=None):
    parts = path.split(".")
    m = model
    for p in parts[:-1]:
        m = m[int(p)] if p.isdigit() else getattr(m, p)
    last = parts[-1]
    cur = m[int(last)] if last.isdigit() else getattr(m, last)
    if new is not None:
        if last.isdigit():
            m[int(last)] = new
        else:
            setattr(m, last, new)
    return cur


def tv_spec(tag):
    base, _, ver = tag.partition("@")
    spec = {nm: (b, we, hp) for nm, b, we, hp in SPEC}
    if base not in spec:
        raise SystemExit(f"torchvision architecture {base!r} is not in SPEC")
    if ver not in ("", "v2") or (ver == "v2" and base not in V2_ARCHS):
        raise SystemExit(f"no weights {tag!r}: use '@v2' only for {V2_ARCHS}")
    b, we, hp = spec[base]
    return b, (we.IMAGENET1K_V2 if ver == "v2" else we.IMAGENET1K_V1), hp


@torch.no_grad()
def tv_main(tag, X, y, dev, bs=256):
    """Main cache: head replaced by Identity; head check with the saved head weights."""
    builder, w, head_path = tv_spec(tag)
    met = w.meta["_metrics"]["ImageNet-1K"]
    model = builder(weights=w).to(dev).eval()
    head = _walk(model, head_path)
    assert isinstance(head, nn.Linear), (tag, type(head))
    Wt, bt = head.weight.detach().clone(), head.bias.detach().clone()
    _walk(model, head_path, nn.Identity())
    mean, std = MEAN.to(dev), STD.to(dev)
    n = len(y)
    F = np.empty((n, Wt.shape[1]), dtype=np.float32)
    top1 = top5 = 0
    for i in range(0, n, bs):
        xb = torch.from_numpy(np.ascontiguousarray(X[i:i + bs])).to(dev, non_blocking=True)
        xb = xb.permute(0, 3, 1, 2).float().div_(255.0).sub_(mean).div_(std)
        f = model(xb).float()
        F[i:i + bs] = f.cpu().numpy()
        tk = (f @ Wt.T + bt).topk(5, dim=1).indices
        yb = torch.from_numpy(y[i:i + bs]).to(dev)[:, None]
        top1 += int((tk[:, :1] == yb).sum())
        top5 += int((tk == yb).sum())
    return F, 100.0 * top1 / n, 100.0 * top5 / n, float(met["acc@1"]), float(met["acc@5"])


@torch.no_grad()
def tv_reextract(tag, paths, y, dev, bs=64):
    """Re-extraction check: weights.transforms() on the JPEG, hook on the input of the last nn.Linear."""
    from PIL import Image
    _, w, _ = tv_spec(tag)
    met = w.meta["_metrics"]["ImageNet-1K"]
    model = models.get_model(tag.split("@")[0], weights=w).to(dev).eval()
    tfm = w.transforms()
    feats = {}
    last = [m for m in model.modules() if isinstance(m, torch.nn.Linear)][-1]
    h = last.register_forward_hook(lambda mod, inp, out: feats.__setitem__("z", inp[0].detach()))
    Z, L = [], []
    for i in range(0, len(paths), bs):
        xb = torch.stack([tfm(Image.open(f).convert("RGB")) for f in paths[i:i + bs]]).to(dev)
        logits = model(xb)
        Z.append(feats["z"].float().cpu())
        L.append(logits.float().cpu())
    h.remove()
    F = torch.cat(Z).numpy().astype(np.float32)
    top1, top5 = topk_acc(torch.cat(L), y)
    return F, top1, top5, float(met["acc@1"]), float(met["acc@5"])


# ----------------------------------------------------------------------------------------------- timm
@torch.no_grad()
def timm_main(tag, X, y, dev, bs=128):
    """Main cache: forward_head(..., pre_logits=True); head check with the checkpoint's own classifier."""
    import timm
    model = timm.create_model(tag, pretrained=True).to(dev).eval()
    cfg = model.pretrained_cfg
    mean = torch.tensor(cfg.get("mean", (0.485, 0.456, 0.406))).view(1, 3, 1, 1).to(dev)
    std = torch.tensor(cfg.get("std", (0.229, 0.224, 0.225))).view(1, 3, 1, 1).to(dev)
    head = model.get_classifier()
    outs, L = [], []
    for i in range(0, len(X), bs):
        xb = torch.from_numpy(np.ascontiguousarray(X[i:i + bs])).to(dev).permute(0, 3, 1, 2).float().div_(255).sub_(mean).div_(std)
        f = model.forward_head(model.forward_features(xb), pre_logits=True).float()
        f = f.reshape(f.shape[0], -1)
        outs.append(f.cpu().numpy())
        L.append(head(f).float().cpu())
    F = np.concatenate(outs)
    top1, top5 = topk_acc(torch.cat(L), y)
    return F, top1, top5, float("nan"), float("nan")


def topk_acc(logits, y):
    yt = torch.from_numpy(np.asarray(y))[:, None]
    tk = logits.topk(5, dim=1).indices
    return 100.0 * float((tk[:, :1] == yt).sum()) / len(y), 100.0 * float((tk == yt).sum()) / len(y)


# ----------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True, help="torchvision:<arch>[@v2] or timm:<pretrained tag>")
    ap.add_argument("--images", type=Path, required=True, help="ImageNet validation dir, one folder per class")
    ap.add_argument("--classes", type=int, default=100, help="K, number of classes (paper: 100)")
    ap.add_argument("--per-class", type=int, default=20, help="m, images per class (paper: 20)")
    ap.add_argument("--seed", type=int, default=20260923 + 300, help="probe seed (paper: 20261223 + draw)")
    ap.add_argument("--out", type=Path, required=True, help="output .npz")
    ap.add_argument("--pipeline", choices=("main", "reextract"), default="main")
    ap.add_argument("--workers", type=int, default=8, help="processes for image decoding")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    a = ap.parse_args()

    src, _, name = a.model.partition(":")
    if src not in ("torchvision", "timm") or not name:
        raise SystemExit("--model must be torchvision:<arch>[@v2] or timm:<name>")
    if a.pipeline == "reextract" and src != "torchvision":
        raise SystemExit("--pipeline reextract is defined for torchvision networks only")
    if a.out.exists():
        raise SystemExit(f"{a.out} exists; refusing to overwrite")

    synsets, items = list_val(a.images)
    y_all = np.array([c for _, c in items], dtype=np.int64)
    cls, idx = stratified_probe(y_all, a.classes, a.per_class, a.seed)
    paths = [items[i][0] for i in idx]
    y = y_all[idx]

    if a.pipeline == "main":
        X = decode(paths, a.workers)
        run = tv_main if src == "torchvision" else timm_main
        F, top1, top5, pub1, pub5 = run(name, X, y, a.device)
    else:
        F, top1, top5, pub1, pub5 = tv_reextract(name, paths, y, a.device)

    np.savez(a.out, features=F.astype(np.float32), labels=y, probe_labels=np.searchsorted(cls, y), classes=cls,
             index=idx, files=np.array([f"{p.parent.name}/{p.name}" for p in paths]),
             head_top1=top1, head_top5=top5, published_acc1=pub1, published_acc5=pub5,
             model=a.model, pipeline=a.pipeline, seed=a.seed)
    msg = f"{a.model}: N={len(y)} D={F.shape[1]} head top-1 {top1:.2f} top-5 {top5:.2f} on the probe"
    if pub1 == pub1:
        msg += f" (published {pub1:.2f} / {pub5:.2f} on all 50,000)"
    print(msg, flush=True)


if __name__ == "__main__":
    main()
