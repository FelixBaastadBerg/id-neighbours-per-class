"""Regenerate the numbers and the figure of Appendix E: the N and r columns of Table 22 and Figure 8.

    python figE_4.py        # under a minute; writes figures/table22_numbers.txt, figures/figure8.pdf,
                            # figures/figure8_numbers.txt

Uses the recorded surrogate measurements in data/trajectory/ (assembled as manifest.py does).
"""
import shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import manifest  # noqa: E402  (its assemble() builds the working tree)

RUN = ['results/analysis/scripts/table22.py', 'results/analysis/scripts/figure8.py']
KEEP = {"results/analysis/scripts/table22_numbers.txt": "table22_numbers.txt",
        "results/analysis/figs/figure8.pdf": "figure8.pdf",
        "results/analysis/scripts/figure8_numbers.txt": "figure8_numbers.txt"}


def main():
    manifest.SOURCES.update(SOURCES)
    work = Path(tempfile.mkdtemp(prefix="appendix_e_"))
    manifest.assemble(work)
    (work / "results/analysis/figs").mkdir(parents=True, exist_ok=True)
    for script in RUN:
        p = work / script
        r = subprocess.run([sys.executable, p.name], cwd=p.parent, capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr[-2000:])
    out = HERE / "figures"; out.mkdir(exist_ok=True)
    for src, name in KEEP.items():
        shutil.copy2(work / src, out / name); print("wrote", out / name)
    shutil.rmtree(work, ignore_errors=True)


SOURCES = {
'results/analysis/scripts/table22.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import json
import os
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
E = HERE.parent
os.chdir(_SUPP_ROOT + "/experiments/trajectory")

BLUE, ORANGE, AQUA, PURPLE = "#2a78d6", "#eb6834", "#1baf7a", "#8a5cd1"
INK, MUTED, GRID, GREY = "#1f1f1e", "#6b6a64", "#e4e3dd", "#9a9990"
mpl.rcParams.update({"font.size": 8.6, "font.family": "serif", "mathtext.fontset": "dejavuserif", "axes.linewidth": 0.7,
                     "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "xtick.labelcolor": INK, "ytick.labelcolor": INK,
                     "axes.spines.top": False, "axes.spines.right": False})
TS, LS, KS = 8.6, 8.6, 7.9

sw = pd.read_csv("surrogate/sweeps.csv"); st = pd.read_csv("surrogate/stats.csv")
st["ep"] = st.model.str.extract(r"@(\d+)$")[0].astype(float)
PANELS = [("TV", "K100_m20", None, "ImageNet\ntorchvision (51)"), ("TIMM", "K100_m20", None, "ImageNet\ntimm (72)"),
          ("R50", "K100_m20", None, "ImageNet\nResNet-50 recipes (16)"), ("SSL", "m20", None, "CIFAR-100\nself-supervised (36)"),
          ("TR", "m20", None, "CIFAR-100\ntransferred (72)"), ("CZ", "m20", None, "CIFAR-100\ntrained, final (66)"),
          ("CK", "m20", 48, "CIFAR-100\ncheckpoints, epoch 48 (61)"), ("CK", "m20", 80, "CIFAR-100\ncheckpoints, epoch 80 (61)")]

def scurve(pop, des, kind, ep):
    s = st[st["pop"] == pop]
    if ep is not None:
        s = s[s.ep == ep]
    s = s.set_index("model")
    w = sw[(sw["pop"] == pop) & (sw.design == des) & (sw.kind == kind) & sw.model.isin(s.index)].pivot_table(index="model", columns="n", values="id").loc[s.index]
    return np.array(w.columns), np.array([np.corrcoef(w[n], np.log(s.err))[0, 1] for n in w.columns])

ti = pd.read_csv("tail_intervention/tailint.csv"); si = pd.read_csv("scale_intervention/scaleint.csv"); no = pd.read_csv("norm_intervention/normalised.csv")
df = ti.merge(si.drop(columns="real"), on=["model", "design", "n"]).merge(no.drop(columns="raw"), on=["model", "design", "n"])
zoos = {"TV": pd.Series({n["model"]: n["published_err5"] for n in json.loads(Path("_zoo_json/networks.json").read_text())}),
        "TIMM": pd.Series({n["model"]: n["top5_err"] for n in json.loads(Path("_zoo_json/rep_selection.json").read_text())})}
M = {"K1000_m2": 2, "K100_m20": 20}

def icurve(zoo, des, col):
    e = zoos[zoo]; d = df[(df.design == des) & df.model.isin(e.index)]
    w = d.pivot_table(index="model", columns="n", values=col)
    return np.array(w.columns), np.array([np.corrcoef(w[q], e.loc[w.index])[0, 1] for q in w.columns])

SER = [("real", "real features", INK, "-"), ("T_norm", "norms equal within class", BLUE, "-"), ("T_cls", "class scales equal", AQUA, "-"),
       ("T_glob", "all norms equal", ORANGE, "-"), ("T_perm", "class scales permuted", GREY, "--")]
PHI = [("L2", r"$\ell_2$ normalised", PURPLE), ("T_cap", "tail cap", PURPLE), ("T_ctrl", "cap control", GREY),
       ("T_norm", "within class", BLUE), ("T_cls", "class scales", AQUA), ("T_perm", "scales permuted", GREY),
       ("T_glob", "all norms equal", ORANGE)]
CELLS = [(zoo, des) for zoo in zoos for des in M]

def phi_values(col):
    rs = []
    for zoo, des in CELLS:
        x, r0 = icurve(zoo, des, "real"); x1, r1 = icurve(zoo, des, col); assert (x == x1).all()
        i = np.argmin(r0); rs.append(r1[i] / r0[i])
    return rs

W, H = 7.0, 4.45
fig = plt.figure(figsize=(W, H))
def ax_in(l, b, w, h, **kw):
    return fig.add_axes([l / W, b / H, w / W, h / H], **kw)
L0, R0 = 0.60, 6.95
AH = 1.28
B1, B2 = 2.80, 0.68
G1 = 0.12; W1 = (R0 - L0 - 3 * G1) / 4
GEF, GFG = 0.36, 1.02
W2 = (R0 - L0 - GEF - GFG) / (2 + 1.30); WG = 1.30 * W2

ROW1 = [("TV", "K100_m20", None, "(A)  ImageNet, torchvision (51)"), ("TIMM", "K100_m20", None, "(B)  ImageNet, timm (72)"),
        ("SSL", "m20", None, "(C)  CIFAR-100, self-supervised (36)"), ("CZ", "m20", None, "(D)  CIFAR-100, trained, final (66)")]
ax1 = []
for j, (pop, des, ep, title) in enumerate(ROW1):
    a = ax_in(L0 + j * (W1 + G1), B1, W1, AH, sharey=ax1[0] if ax1 else None); ax1.append(a)
    n_net = len(st[st["pop"] == pop]) if ep is None else int((st[st["pop"] == pop].ep == ep).sum())
    assert f"({n_net})" in title, (title, n_net)
    a.axvspan(0.5, 1, color=GRID, lw=0); a.axhline(0, color=MUTED, lw=0.6)
    for kind, c, lab, lw in (("real", INK, "real features", 1.6), ("S_geo", ORANGE, "geometry surrogate", 1.4)):
        x, r = scurve(pop, des, kind, ep); a.plot(x / 20, r, color=c, lw=lw, label=lab, ls="-" if kind == "real" else "--")
    a.set_xscale("log"); a.set_ylim(-1, 1); a.set_xticks([0.1, 1, 10]); a.set_xticklabels(["0.1", "1", "10"])
    a.xaxis.set_minor_locator(mpl.ticker.LogLocator(subs=np.arange(2, 10) * 0.1, numticks=20))
    a.set_yticks([-1, -0.5, 0, 0.5, 1])
    a.set_xlabel("ranks per class $n/m$", fontsize=LS)
    t1, t2 = title.split(", ", 1)
    a.set_title(f"{t1},\n{t2}", fontsize=TS, loc="left", pad=3, linespacing=1.05)
    if j:
        plt.setp(a.get_yticklabels(), visible=False)
ax1[0].set_ylabel("$r$(ID$_n$, log error)", fontsize=LS)
ax1[3].legend(frameon=False, fontsize=7.8, loc="lower left", handlelength=2.2, borderpad=0.1, labelspacing=0.25, bbox_to_anchor=(0.0, 0.02))

ax2 = []
for j, (zoo, des) in enumerate([("TV", "K100_m20"), ("TIMM", "K1000_m2")]):
    a = ax_in(L0 + j * (W2 + GEF), B2, W2, AH); ax2.append(a)
    m = M[des]; a.axvspan(0.5, 1, color=GRID, lw=0); a.axhline(0, color=MUTED, lw=0.6)
    for col, lab, c, ls in SER:
        x, r = icurve(zoo, des, col); a.plot(x / m, r, color=c, ls=ls, lw=1.6 if col != "T_perm" else 1.2, label=lab)
    a.set_xscale("log"); a.set_ylim(-0.75, 1); a.set_xlabel("ranks per class $n/m$", fontsize=LS)
    a.set_yticks([-0.5, 0, 0.5, 1])
    tk = [0.1, 1, 10] if m == 20 else [1, 10, 100]; a.set_xticks(tk); a.set_xticklabels([f"{t:g}" for t in tk])
    a.xaxis.set_minor_locator(mpl.ticker.LogLocator(subs=np.arange(2, 10) * 0.1, numticks=20))
    K = des.split("_")[0][1:]
    a.set_title(f"({'EF'[j]})  {'ImageNet, torchvision' if zoo == 'TV' else 'ImageNet, timm'}\n$K={K}$, $m={m}$", fontsize=TS, loc="left", pad=3, linespacing=1.05)
ax2[0].set_ylabel("$r$(ID$_n$, top-5 error)", fontsize=LS)
h, l = ax2[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=7.6, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.0), handlelength=1.6, columnspacing=0.9, handletextpad=0.4, borderpad=0.2)

b = ax_in(R0 - WG, B2, WG, AH); PH = {}
y = np.arange(len(PHI))[::-1]
for yi, (col, lab, c) in zip(y, PHI):
    rs = phi_values(col); PH[col] = rs
    b.plot([min(rs), max(rs)], [yi, yi], color=c, lw=1.3); b.scatter(rs, [yi] * 4, s=16, color=c, zorder=3, edgecolor="white", lw=0.5)
b.axvline(1, color=MUTED, lw=0.6, ls=":"); b.axvline(0, color=MUTED, lw=0.6)
b.set_yticks(y); b.set_yticklabels([p[1] for p in PHI], fontsize=KS); b.set_xlabel(r"negative branch kept, $\phi$", fontsize=LS)
b.set_xlim(-0.8, 1.15); b.set_xticks([-0.5, 0, 0.5, 1]); b.set_ylim(-0.6, len(PHI) - 0.4)
b.tick_params(axis="y", length=0)
b.set_title("(G)  all four cells", fontsize=TS, loc="left", pad=3)

for a in fig.axes:
    a.tick_params(labelsize=KS)
out = E / "figs" / "table22_surrogate.pdf"; fig.savefig(out); print("saved", out)
tb = fig.get_tightbbox(fig.canvas.get_renderer()); print(f"content bbox (in): x {tb.x0:.3f}..{tb.x1:.3f} of {W}, y {tb.y0:.3f}..{tb.y1:.3f} of {H}")
assert tb.x0 >= 0 and tb.y0 >= 0 and tb.x1 <= W and tb.y1 <= H, "content clipped at figure edge"

L = ["# Table 22 numbers (recomputed from experiments/trajectory data by table22.py)", "",
     "## (i) surrogate-vs-real curve correlation (Pearson across n of r_real(n) and r_S_geo(n))",
     "## populations = PANELS list of plot_surrogate.py (CK split by epoch as there); plus the pooled CK row used by",
     "## surrogate_analyze.py's 7 primary populations, for reference"]
cc = {}
for pop, des, ep, title in PANELS + [("CK", "m20", None, "CIFAR-100\ncheckpoints, all epochs pooled (366)")]:
    x0, r0 = scurve(pop, des, "real", ep); x1, r1 = scurve(pop, des, "S_geo", ep); assert (x0 == x1).all()
    c = np.corrcoef(r0, r1)[0, 1]; cc[(pop, ep)] = c
    L.append(f"{pop:5s} {des:9s} ep={str(ep):5s} {title.replace(chr(10), ' '):45s} curve corr = {c:+.3f}  (n points={len(x0)})")
p8 = [cc[(p, e)] for p, _, e, _ in PANELS]
p7 = [cc[(p, None)] for p in ("TV", "TIMM", "R50", "SSL", "TR", "CZ", "CK")]
row1 = [cc[(p, None)] for p in ("TV", "TIMM", "SSL", "CZ")]
L += [f"8 PANELS populations: min {min(p8):+.3f}, max {max(p8):+.3f}; >=0.80 in {sum(v >= 0.8 for v in p8)}/8",
      f"7 primary populations (CK pooled over epochs, as in surrogate_analyze.py): min {min(p7):+.3f}, max {max(p7):+.3f}; >=0.80 in {sum(v >= 0.8 for v in p7)}/7",
      f"4 populations drawn in row 1: " + ", ".join(f"{v:+.2f}" for v in row1), "",
      "## (ii) phi = r_int / r_real at the rank where the real curve is most negative, per zoo x design cell",
      "## cells in order: " + ", ".join(f"{z}/{d}" for z, d in CELLS)]
for col, lab, _ in PHI:
    rs = PH[col]
    cells = ", ".join(f"{z}/{d}: {v:+.3f}" for (z, d), v in zip(CELLS, rs))
    L.append(f"{col:7s} ({lab:20s}) {cells}   | min {min(rs):+.3f}  max {max(rs):+.3f}")
L += ["", "## rank (n) and r_real at the most negative point, per cell"]
for zoo, des in CELLS:
    x, r0 = icurve(zoo, des, "real"); i = np.argmin(r0)
    L.append(f"{zoo}/{des}: n={int(x[i])} (n/m={x[i] / M[des]:.2f}), r_real={r0[i]:+.3f}, networks={df[(df.design == des) & df.model.isin(zoos[zoo].index)].model.nunique()}")
txt = "\n".join(L) + "\n"
print(txt); (HERE / "table22_numbers.txt").write_text(txt)
''',
'results/analysis/scripts/figure8.py': r'''import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt

import plot_style as S

NUM = []
E = S.err5_matched()
sw = pd.read_csv(S.TRAJ + "surrogate/sweeps.csv"); st = pd.read_csv(S.TRAJ + "surrogate/stats.csv")
st["ep"] = st.model.str.extract(r"@(\d+)$")[0].astype(float)
for pop in ("TV", "TIMM", "R50"):
    k = st["pop"] == pop
    assert np.allclose(st.loc[k, "err"].values, E.reindex(st.loc[k, "model"]).values, atol=1e-9), pop
PANELS = [("TV", "K100_m20", None, "ImageNet\ntorchvision (51)"), ("TIMM", "K100_m20", None, "ImageNet\ntimm (72)"),
          ("R50", "K100_m20", None, "ImageNet\nResNet-50 recipes (16)"),
          ("SSL", "m20", None, "CIFAR-100\nself-supervised (36)"),
          ("TR", "m20", None, "CIFAR-100\ntransferred (72)"), ("CZ", "m20", None, "CIFAR-100\ntrained, final (66)"),
          ("CK", "m20", 48, "CIFAR-100, epoch 48\ncheckpoints (61)"),
          ("CK", "m20", 80, "CIFAR-100, epoch 80\ncheckpoints (61)")]

def curve(pop, des, kind, ep):
    s = st[st["pop"] == pop]
    if ep is not None:
        s = s[s.ep == ep]
    s = s.set_index("model")
    w = sw[(sw["pop"] == pop) & (sw.design == des) & (sw.kind == kind) & sw.model.isin(s.index)].pivot_table(index="model", columns="n", values="id").loc[s.index]
    return np.array(w.columns), np.array([np.corrcoef(w[n], np.log(s.err))[0, 1] for n in w.columns])

W = 7.0
L0, AW, GC = 0.66, 1.49, 0.12
B0, AH, GR = 0.80, 0.98, 0.62
H = round(B0 + 2 * AH + GR + 0.46, 2)
fig = plt.figure(figsize=(W, H))
axs = []
for j, (pop, des, ep, ttl) in enumerate(PANELS):
    r, c = divmod(j, 4)
    a = S.ax_in(fig, L0 + c * (AW + GC), B0 + (1 - r) * (AH + GR), AW, AH,
                sharey=axs[0] if axs else None, sharex=axs[0] if axs else None); axs.append(a)
    n_net = len(st[st["pop"] == pop]) if ep is None else int((st[st["pop"] == pop].ep == ep).sum())
    assert f"({n_net})" in ttl, (ttl, n_net)
    S.crossover(a); S.zero(a)
    cur = {}
    for kind, col, lab, lw, ls in (("real", S.INK, "real features", 1.6, "-"),
                                   ("S_geo", S.SUR, "synthetic data", 1.4, (0, (3.4, 1.8)))):
        x, rr = curve(pop, des, kind, ep); a.plot(x / 20, rr, color=col, lw=lw, label=lab, ls=ls); cur[kind] = (x, rr)
    assert (cur["real"][0] == cur["S_geo"][0]).all()
    NUM.append(f"{ttl.replace(chr(10), ' '):42s} r(real curve, surrogate curve) over n = "
               f"{np.corrcoef(cur['real'][1], cur['S_geo'][1])[0, 1]:+.3f}; real: max {cur['real'][1].max():+.3f}, "
               f"min {cur['real'][1].min():+.3f}")
    a.set_xscale("log"); a.set_ylim(-1, 1); a.set_xticks([0.1, 1, 10]); a.set_xticklabels(["0.1", "1", "10"])
    a.xaxis.set_minor_locator(mpl.ticker.LogLocator(subs=np.arange(2, 10) * 0.1, numticks=20))
    a.set_yticks([-1, 0, 1]); a.set_yticklabels([S.MINUS + "1", "0", "1"])
    S.title(a, ttl, x=0, pad=5)
    if c:
        a.tick_params(labelleft=False)
fig.text(0.16 / W, (B0 + AH + GR / 2) / H, "correlation with log error", rotation=90, ha="center", va="center",
         fontsize=S.FS_LAB)
fig.text((L0 + 2 * AW + 1.5 * GC) / W, (B0 - 0.30) / H, "neighbours per class $n/m$", ha="center", va="top",
         fontsize=S.FS_LAB)
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", bbox_to_anchor=((L0 + 2 * AW + 1.5 * GC) / W, 0.0), ncol=2, handlelength=2.4,
           columnspacing=1.8)
S.save(fig, "figure8", include_width=S.LINEWIDTH)
txt = "# Figure 8 numbers (surrogate; ImageNet errors = err5_matched, asserted)\n" + "\n".join(NUM) + "\n"
(S.HERE / "figure8_numbers.txt").write_text(txt); print(txt)
''',
'results/analysis/scripts/plot_style.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import itertools
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
E5 = HERE.parent
FIGS = E5 / "figs"
DATA = E5 / "data"
P = _SUPP_ROOT + "/results/"
MECH = P + "imagenet/"
X = P + "confirmatory/"
TRAJ = _SUPP_ROOT + "/experiments/trajectory/"

LINEWIDTH = 5.5
W_FULL = 7.0

INK, MUTED = "#1f1f1e", "#6b6a64"
MEAS = INK
RES, CEN = "#2e8b57", "#e07b00"
SUR = CEN
HELD = "#2a78d6"
VIOLET, BROWN = "#7b52c7", "#8c5a2b"
CROSS = "#e4e3dd"
NULLBAND = "#d4d4d4"
GRIDGREY = "#9a9990"

FS = 9.0
FS_LAB = 9.2
FS_TIT = 9.2

mpl.rcParams.update({
    "font.size": FS, "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"],
    "mathtext.fontset": "dejavusans",
    "axes.linewidth": 0.7, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "axes.labelsize": FS_LAB, "axes.titlesize": FS_TIT,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
    "xtick.labelsize": FS, "ytick.labelsize": FS, "legend.fontsize": FS, "legend.title_fontsize": FS,
    "xtick.major.size": 3.0, "ytick.major.size": 3.0, "xtick.minor.size": 1.6, "ytick.minor.size": 1.6,
    "xtick.major.pad": 2.5, "ytick.major.pad": 2.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "legend.handlelength": 1.6, "legend.handletextpad": 0.45,
    "legend.labelspacing": 0.25, "legend.borderpad": 0.15, "legend.borderaxespad": 0.2,
    "legend.columnspacing": 1.0,
    "lines.linewidth": 1.3, "lines.markersize": 3.2,
    "pdf.fonttype": 42, "savefig.dpi": 300,
})

MINUS = "−"

def mcol(m):
    return plt.cm.viridis(0.06 + 0.78 * np.log(m) / np.log(50))

def signed(v, nd=2):
    return f"{v:+.{nd}f}".replace("-", MINUS)

def err5_matched():
    ea = pd.read_csv(P + "errors/err_audited.csv").set_index("model")
    assert len(ea) == 222 and ea.err5_matched.notna().all()
    return ea.err5_matched

def title(ax, text, x=None, pad=8, **kw):
    kw = dict(loc="left", pad=pad, fontsize=FS_TIT, **kw)
    if x is not None:
        kw["x"] = x
    ax.set_title(text, **kw)

def zero(ax, **kw):
    kw.setdefault("label", "_nohit")
    ax.axhline(0, color=MUTED, lw=0.7, zorder=1, **kw)

def corr_axis(ax, label=True, ticks=True, full=True):
    ax.set_ylim(-1, 1)
    if full:
        ax.set_yticks([-1, -0.5, 0, 0.5, 1])
        ax.set_yticklabels([MINUS + "1", MINUS + "0.5", "0", "0.5", "1"])
    else:
        ax.set_yticks([-1, 0, 1])
        ax.set_yticklabels([MINUS + "1", "0", "1"])
    zero(ax)
    if not ticks:
        ax.tick_params(labelleft=False)
    if label is True:
        ax.set_ylabel("correlation with log error")
    elif label:
        ax.set_ylabel(label)

def crossover(ax, lo=0.5, hi=1.0, line=True, **kw):
    ax.axvspan(lo, hi, color=CROSS, lw=0, zorder=0, **kw)
    if line:
        ax.axvline(hi, color="#5b5a55", lw=1.0, ls=(0, (1.0, 1.6)), zorder=2, label="_nohit")

def log_x(ax, ticks, labels=None):
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(mpl.ticker.FixedLocator(ticks))
    ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    ax.set_xticklabels(labels if labels is not None else [str(t) for t in ticks])

NM_TICKS = {1 / 20: "1/20", 1 / 10: "1/10", 1 / 4: "1/4", 1 / 2: "1/2", 1: "1", 2: "2", 4: "4", 16: "16", 64: "64"}

def nm_axis(ax, ticks, xlim=None, label=True):
    log_x(ax, ticks, [NM_TICKS.get(t, f"{t:g}") for t in ticks])
    if xlim is not None:
        ax.set_xlim(*xlim)
    if label:
        ax.set_xlabel("neighbours per class $n/m$")

def _texts(fig):
    drawn, ticklabels = set(), set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tk in axis.get_major_ticks() + axis.get_minor_ticks():
                ticklabels.update((id(tk.label1), id(tk.label2)))
            for tk in axis._update_ticks():
                drawn.update((id(tk.label1), id(tk.label2)))
    out = []
    for t in fig.findobj(mpl.text.Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        if t.axes is not None and not t.axes.get_visible():
            continue
        if id(t) in ticklabels and id(t) not in drawn:
            continue
        out.append(t)
    return out

def _line_points(ln):
    ax = ln.axes
    xy = ln.get_transform().transform(np.column_stack(ln.get_data()).astype(float))
    xy = xy[np.isfinite(xy).all(1)]
    if len(xy) == 0:
        return xy, 0.0
    pts = [xy[:1]]
    for a, b in zip(xy[:-1], xy[1:]):
        k = int(min(4000, max(2, np.hypot(*(b - a)))))
        pts.append(a + (b - a) * np.linspace(0, 1, k)[:, None])
    pts = np.vstack(pts) if ln.get_linestyle() not in ("None", "", " ") else xy
    if ln.get_clip_on():
        bb = ax.bbox
        pts = pts[(pts[:, 0] >= bb.x0 - 0.5) & (pts[:, 0] <= bb.x1 + 0.5) &
                  (pts[:, 1] >= bb.y0 - 0.5) & (pts[:, 1] <= bb.y1 + 0.5)]
    ms = ln.get_markersize() * ax.figure.dpi / 72 / 2 if ln.get_marker() not in (None, "None", "", " ") else 0
    return pts, ms

def _hits(fig, bb, axes, pad=1.5):
    hits = []
    for ax in axes:
        for ln in ax.get_lines():
            if not ln.get_visible() or ln.get_label() == "_nohit":
                continue
            pts, ms = _line_points(ln)
            if len(pts) == 0:
                continue
            inside = ((pts[:, 0] > bb.x0 - pad - ms) & (pts[:, 0] < bb.x1 + pad + ms) &
                      (pts[:, 1] > bb.y0 - pad - ms) & (pts[:, 1] < bb.y1 + pad + ms))
            if inside.any():
                hits.append(ln.get_label())
        for col in ax.collections:
            if not isinstance(col, mpl.collections.PathCollection) or not col.get_visible():
                continue
            if col.get_label() == "_nohit":
                continue
            off = col.get_offset_transform().transform(col.get_offsets())
            if len(off) == 0:
                continue
            if col.get_clip_on():
                abb = ax.bbox
                off = off[(off[:, 0] >= abb.x0) & (off[:, 0] <= abb.x1) & (off[:, 1] >= abb.y0) & (off[:, 1] <= abb.y1)]
            s = np.sqrt(np.max(col.get_sizes())) * fig.dpi / 72 / 2 if len(col.get_sizes()) else 0
            inside = ((off[:, 0] > bb.x0 - pad - s) & (off[:, 0] < bb.x1 + pad + s) &
                      (off[:, 1] > bb.y0 - pad - s) & (off[:, 1] < bb.y1 + pad + s))
            if inside.any():
                hits.append(col.get_label())
    return hits

def audit(fig, name, include_width, min_print_pt=7.0, allow_overlap=()):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    Wi, Hi = fig.get_size_inches()
    scale = include_width / Wi
    minpt = min_print_pt / scale
    problems = []

    legends = []
    for ax in fig.axes:
        lg = ax.get_legend()
        if lg is not None and lg.get_visible():
            legends.append((ax.get_title(loc="left")[:20] or "axes legend", lg.get_window_extent(r)))
        for t in ax.texts:
            if t.get_visible() and t.get_text().strip() and t.get_label() != "_nohit":
                h = _hits(fig, t.get_window_extent(r), [ax])
                if h:
                    problems.append(f"line through text {t.get_text()!r}: {h}")
    for lg in fig.legends:
        if lg.get_visible():
            legends.append(("figure legend", lg.get_window_extent(r)))
    for lab, bb in legends:
        h = _hits(fig, bb, fig.axes)
        if h:
            problems.append(f"data through legend [{lab}]: {h}")
    for (l1, b1), (l2, b2) in itertools.combinations(legends, 2):
        if min(b1.x1, b2.x1) - max(b1.x0, b2.x0) > 1 and min(b1.y1, b2.y1) - max(b1.y0, b2.y0) > 1:
            problems.append(f"legends overlap: {l1} / {l2}")
    W, H = fig.get_size_inches() * fig.dpi
    ts = _texts(fig)
    small = [(t.get_text(), t.get_fontsize()) for t in ts if t.get_fontsize() < minpt - 1e-6]
    if small:
        problems.append(f"text below {minpt:.2f} pt: {small}")
    boxes = []
    for t in ts:
        bb = t.get_window_extent(r)
        if bb.width == 0 or bb.height == 0:
            continue
        if not (bb.x0 >= -0.5 and bb.y0 >= -0.5 and bb.x1 <= W + 0.5 and bb.y1 <= H + 0.5):
            problems.append(f"text outside canvas: {t.get_text()!r}")
        boxes.append((t, bb))
    bad = []
    for (t1, b1), (t2, b2) in itertools.combinations(boxes, 2):
        ov_w = min(b1.x1, b2.x1) - max(b1.x0, b2.x0)
        ov_h = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
        if ov_w > 1.0 and ov_h > 1.0:
            pair = (t1.get_text(), t2.get_text())
            if pair in allow_overlap or pair[::-1] in allow_overlap:
                continue
            bad.append(pair)
    if bad:
        problems.append(f"overlapping texts: {bad}")
    tb = fig.get_tightbbox(r)
    fmin = min(t.get_fontsize() for t, _ in boxes)
    print(f"{name}: {Wi:.2f} x {Hi:.2f} in, included at {include_width:.2f} in (scale {scale:.3f}); {len(boxes)} texts, "
          f"min font {fmin:.2f} pt (= {fmin * scale:.2f} pt on the page; floor {min_print_pt:g}); "
          f"content bbox x {tb.x0:.3f}..{tb.x1:.3f}, y {tb.y0:.3f}..{tb.y1:.3f}")
    if not (tb.x0 >= 0 and tb.y0 >= 0 and tb.x1 <= Wi + 1e-6 and tb.y1 <= Hi + 1e-6):
        problems.append("content clipped at the figure edge")
    for p in problems:
        print(f"  PROBLEM {name}: {p}")
    return problems, fmin * scale

def save(fig, stem, include_width=LINEWIDTH, min_print_pt=7.0, allow_overlap=(), strict=True):
    problems, pmin = audit(fig, stem, include_width, min_print_pt, allow_overlap)
    out = FIGS / f"{stem}.pdf"
    fig.savefig(out)
    print("saved", out)
    assert not (strict and problems), f"{stem}: {len(problems)} layout problems (PDF written for inspection)"
    return out

def ax_in(fig, l, b, w, h, **kw):
    W, H = fig.get_size_inches()
    return fig.add_axes([l / W, b / H, w / W, h / H], **kw)

def legend_below(ax, handles=None, labels=None, dy=0.0, fig=None, x=0.5, **kw):
    kw.setdefault("loc", "upper center")
    kw.setdefault("borderaxespad", 0.0)
    kw.setdefault("frameon", False)
    args = [] if handles is None else [handles, labels]
    return ax.legend(*args, bbox_to_anchor=(x, dy), **kw)
''',
}

if __name__ == "__main__":
    main()
