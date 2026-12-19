#!/usr/bin/env python3
"""Numbers added in the revised paper (after the September submission), written to numbers/revision.tex.

Run after manifest.py:  python revision_numbers.py
Reads:
  data/imagenet/occupancy_shells.csv  share of queries whose n-th (P_n) and 2n-th (P_2n) neighbour is a classmate,
                                      per network, design and neighbour count n (194 ImageNet networks)
  data/imagenet/grid_crossings.csv    neighbour count n* at which the correlation with error crosses zero,
                                      for each of the 20 probe designs (K classes, m images per class)
  numbers/macros.tex                  written by manifest.py (for the ViT class-means term of Table 19)
"""
import csv, os, re, statistics
from decimal import Decimal, ROUND_HALF_UP

here = os.path.dirname(os.path.abspath(__file__))
path = lambda *p: os.path.join(here, *p)

def r2(x):
    """Round half up to two decimals, as the paper does."""
    return str(Decimal(str(round(x, 6))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

occ = list(csv.DictReader(open(path("data", "imagenet", "occupancy_shells.csv"))))

def median_share(design, n, shell):
    vals = [float(r[shell]) for r in occ if r["design"] == design and int(r["n"]) == n]
    return statistics.median(vals), len(vals)

macros = []
def put(name, value, note):
    macros.append(f"\\newcommand{{\\{name}}}{{{value}}}  % {note}")

# Shell occupancies, introduction and Table 1. Stratified probe K=100, m=20; published design K=1000, m about 2.
for name, design, n, shell, note in [
    ("OCCINNERSMALL", "m20K100", 1, "P_n", "stratified, n = m/20: median P_n"),
    ("OCCINNERHALF", "m20K100", 10, "P_n", "stratified, n = m/2: median P_n"),
    ("OCCOUTERHALF", "m20K100", 10, "P_2n", "stratified, n = m/2: median P_2n"),
    ("OCCINNERTWOM", "m20K100", 40, "P_n", "stratified, n = 2m: median P_n"),
    ("OCCPUBONE", "published", 1, "P_n", "published design, n = 1: median P_1"),
    ("OCCPUBTWO", "published", 1, "P_2n", "published design, n = 1: median P_2"),
]:
    v, k = median_share(design, n, shell)
    put(name, r2(v), f"{note} = {v:.4f} over {k} networks")

# Range of the crossing n*/m over the 20 probe designs (Section 2).
ratios = [float(r["ratio"]) for r in csv.DictReader(open(path("data", "imagenet", "grid_crossings.csv")))]
put("CROSSMIN", r2(min(ratios)), f"smallest n*/m over {len(ratios)} designs = {min(ratios):.4f}")
put("CROSSMAX", r2(max(ratios)), f"largest n*/m over {len(ratios)} designs = {max(ratios):.4f}")

# The ViT family's class-means term (Table 19), quoted in Section 3.1.
m = re.search(r"\\newcommand\{\\SGVITCEN\}\{([^}]*)\}", open(path("numbers", "macros.tex")).read())
if m is None:
    raise SystemExit("numbers/macros.tex has no \\SGVITCEN: run manifest.py first")
put("DECOMPVITR", m.group(1), "r(class-means term, log error), ViT family, n = 4m (same value as \\SGVITCEN)")

with open(path("numbers", "revision.tex"), "w") as f:
    f.write("% Numbers added in the revised paper, written by revision_numbers.py.\n")
    f.write("\n".join(macros) + "\n")
print(f"numbers/revision.tex: {len(macros)} macros")
