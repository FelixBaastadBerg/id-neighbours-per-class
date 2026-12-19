"""Regenerate the paper's computed macros from the recorded per-cell measurements in data/.

    python manifest.py          # about 3 minutes; writes numbers/macros.tex

The analysis code is embedded below (SOURCES: one entry per script, in the order they run).  manifest.py writes
the scripts and a copy of data/ into a temporary working tree, runs them there, and collects every macro they
define into numbers/macros.tex: one block per analysis, headed by the data folders it reads, then the values that
are copied from verification records (data/copied_values.csv) in a marked block at the end.  Requires numpy,
scipy, pandas and matplotlib; reads nothing outside this folder.
"""
import csv, os, re, shutil, stat, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT_FOLDERS = {"ansuini_support", "trajectory"}      # data/<these> sit under experiments/, the rest under results/
NUMBERS = "results/analysis/numbers"                        # where the scripts read and write macro files
OUTPUT_FOLDERS = ['results', 'results/analysis/data', 'results/analysis/data/band', 'results/analysis/data/diagnostic', 'results/analysis/data/dups', 'results/analysis/data/era', 'results/analysis/data/lmcount', 'results/analysis/data/ncruns', 'results/analysis/data/oneimg', 'results/analysis/data/ood', 'results/analysis/data/reflinv', 'results/analysis/data/scale', 'results/analysis/data/wrrev', 'results/analysis/figs', 'results/analysis/numbers', 'results/analysis/scripts', 'results/analysis/tables', 'results/continuation/continuation', 'results/gap_null', 'results/imagenet', 'results/readouts', 'results/transport/results']
ROOT_OUTPUTS = {'main_numbers.tex': 'm00_main.tex', 'verification_numbers.tex': 'm01_verification.tex', 'transport_numbers.tex': 'm02_transport.tex', 'shapley_numbers.tex': 'm03_shapley.tex'}  # chain outputs, copied into NUMBERS
STATIC = ['m07_records_k.tex', 'm08_records_l.tex', 'm10_unsigned.tex', 'm11_records_a.tex', 'm12_records_c.tex', 'm15_records_f.tex', 'm19_records_h.tex', 'm23_records_app_b.tex', 'm24_records_app_c.tex', 'm25_records_app_d.tex', 'm26_records_app_g.tex', 'm27_records_z.tex']           # macro files rebuilt from data/copied_values.csv
PAPER_ORDER = ['m00_main.tex', 'm01_verification.tex', 'm02_transport.tex', 'm03_shapley.tex', 'm27_records_z.tex', 'm23_records_app_b.tex', 'm24_records_app_c.tex', 'm25_records_app_d.tex', 'm26_records_app_g.tex', 'm11_records_a.tex', 'm12_records_c.tex', 'm13_confounds.tex', 'm17_scale.tex', 'm15_records_f.tex', 'm16_collapse.tex', 'm18_reflection.tex', 'm19_records_h.tex', 'm22_within_run.tex', 'm20_shifted_sets.tex', 'm21_one_image.tex', 'm04_band.tex', 'm05_diagnostic.tex', 'm06_duplicates.tex', 'm07_records_k.tex', 'm08_records_l.tex', 'm09_contraction.tex', 'm10_unsigned.tex', 'm14_rounded.tex']
GENERATED = {'m00_main.tex': ['main manifest: estimates, readouts, occupancies and correlations on the ImageNet probes', ['data/ansuini_support/results/', 'data/imagenet/centroid_dist_cv_val.csv', 'data/imagenet/centroid_query_cv.csv', 'data/imagenet/contraction.csv', 'data/imagenet/counterexample/', 'data/imagenet/delta.csv', 'data/imagenet/err5_all.csv', 'data/imagenet/fam_baselines.csv', 'data/imagenet/fam_sweeps.csv', 'data/imagenet/fourarm.csv', 'data/imagenet/grid_crossings.csv', 'data/imagenet/mech/', 'data/imagenet/metric_pilot_222.csv', 'data/imagenet/negs_full_222.csv', 'data/imagenet/negsfast_0.csv', 'data/imagenet/negsfast_1.csv', 'data/imagenet/negsfast_2.csv', 'data/imagenet/negsfast_3.csv', 'data/imagenet/negsfast_4.csv', 'data/imagenet/origdesign_222.csv', 'data/imagenet/peer_222.csv', 'data/imagenet/purity/', 'data/imagenet/sweeps/', 'data/imagenet/traj_csv/']], 'm01_verification.tex': ['readouts, continuation, significance, reversal and verification tests', ['data/continuation/continuation/', 'data/imagenet/centroid_dist_cv_val.csv', 'data/imagenet/err5_all.csv', 'data/imagenet/mech/', 'data/imagenet/sweeps/', 'data/imagenet/traj_csv/', 'data/readouts/crossing_at_x.csv', 'data/readouts/followup/', 'data/readouts/hrace/', 'data/readouts/roadmap/', 'data/readouts/sixty_law_loo.csv', 'data/readouts/vit/', 'data/reversal_tests/out/', 'data/reversal_tests/sig/', 'data/significance/sig/', 'data/verification/out/', 'data/verification/out_b/', 'data/verification/sig/']], 'm02_transport.tex': ['transport and bridge tests', ['data/continuation/significance/']], 'm03_shapley.tex': ['decomposition and reflection replication', ['data/continuation/continuation/', 'data/readouts/roadmap/', 'data/shapley/raw/', 'data/shapley/results/']], 'm04_band.tex': ['band additivity', ['data/readouts/roadmap/']], 'm05_diagnostic.tex': ['class-summary diagnostic', ['data/confirmatory/primary_confirmatory/', 'data/errors/err_audited.csv', 'data/imagenet/mech/']], 'm06_duplicates.tex': ['near-duplicate classes', ['data/analysis/data/']], 'm09_contraction.tex': ['within-class contraction (Table 5)', ['data/imagenet/contraction.csv']], 'm13_confounds.tex': ['cohorts, confounds and scorecard', ['data/analysis/data/']], 'm14_rounded.tex': ['rounded copies of the macros above', []], 'm16_collapse.tex': ['collapse statistics along training', ['data/analysis/data/', 'data/imagenet/delta.csv', 'data/imagenet/density.csv', 'data/trajectory/surrogate/']], 'm17_scale.tex': ['network scale', ['data/analysis/data/', 'data/confirmatory/primary_confirmatory/', 'data/errors/err_audited.csv', 'data/imagenet/fourarm.csv', 'data/imagenet/purity/']], 'm18_reflection.tex': ['what the reflection leaves fixed', ['data/analysis/data/', 'data/readouts/followup/', 'data/readouts/hrace/']], 'm20_shifted_sets.tex': ['shifted test sets and first-generation weights', []], 'm21_one_image.tex': ['one image per class', ['data/analysis/data/', 'data/confirmatory/blur_intervention/', 'data/continuation/continuation/', 'data/errors/err_audited.csv', 'data/imagenet/err5_all.csv', 'data/imagenet/purity/']], 'm22_within_run.tex': ['within-run reversal', []]}
RUN = ['results/imagenet/manifest_main.py', 'results/readouts/manifest_readouts.py', 'results/continuation/manifest_continuation.py', 'results/gap_null/manifest_gap_null.py', 'results/significance/manifest_significance.py', 'results/significance_summary/manifest_significance_summary.py', 'results/reversal_tests/manifest_reversal.py', 'results/continuation/continuation/summarize.py', 'results/gap_null/gapnull.py', 'results/verification/manifest_verification.py', 'results/transport/transport_numbers.py', 'results/shapley/manifest_shapley.py', 'results/analysis/scripts/band_analyze.py', 'results/analysis/scripts/contr_emit.py', 'results/analysis/scripts/diagnostic.py', 'results/analysis/scripts/dups_emit.py', 'results/analysis/scripts/dups_t1_analyze.py', 'results/analysis/scripts/dups_t2_analyze.py', 'results/analysis/scripts/dups_t3_analyze.py', 'results/analysis/scripts/era_analyze.py', 'results/analysis/scripts/lmcount_analyze.py', 'results/analysis/scripts/ncruns_analyze.py', 'results/analysis/scripts/num_cohorts.py', 'results/analysis/scripts/num_confounds.py', 'results/analysis/scripts/num_emit.py', 'results/analysis/scripts/num_lm_readouts.py', 'results/analysis/scripts/num_ncstats.py', 'results/analysis/scripts/num_plateau.py', 'results/analysis/scripts/num_power14.py', 'results/analysis/scripts/num_scale.py', 'results/analysis/scripts/num_scorecard.py', 'results/analysis/scripts/oneimg_analyze.py', 'results/analysis/scripts/ood_analyze.py', 'results/analysis/scripts/shifted_sets_emit.py', 'results/analysis/scripts/wrrev_analyze.py', 'results/analysis/scripts/num_round.py', 'results/analysis/scripts/reflinv_analyze.py']
MACRO = re.compile(r"^\\(newcommand|renewcommand)\{?\\([A-Za-z]+)\}?\{(.*)\}\s*(%.*)?$")


def assemble(work):
    for src in (HERE / "data").rglob("*"):
        rel = src.relative_to(HERE / "data")
        if not src.is_file() or rel.as_posix() in ("copied_values.csv", "models.csv"):
            continue
        top = "experiments" if rel.parts[0] in EXPERIMENT_FOLDERS else "results"
        dst = work / top / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    for path, code in SOURCES.items():
        dst = work / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(code)
    for d in OUTPUT_FOLDERS:
        (work / d).mkdir(parents=True, exist_ok=True)
    groups = {}
    with open(HERE / "data" / "copied_values.csv") as fh:
        for row in csv.DictReader(fh):
            groups.setdefault(row["group"], []).append(row)
    for name in STATIC:
        group = name.split("_", 1)[1][:-4]
        (work / NUMBERS / name).write_text("".join("\\%s{\\%s}{%s}\n" % (r["command"], r["macro"], r["value"])
                                                    for r in groups[group]))
    shim = work / "bin"; shim.mkdir()                        # the scripts call "python" for their sub-steps
    (shim / "python").symlink_to(sys.executable)
    return str(shim) + os.pathsep + os.environ.get("PATH", "")


def macros(path):
    out = {}
    for line in Path(path).read_text(errors="replace").splitlines():
        m = MACRO.match(line.strip())
        if m:
            out[m.group(2)] = (m.group(1), m.group(3))
    return out


def main():
    work = Path(tempfile.mkdtemp(prefix="manifest_"))
    env = dict(os.environ, PATH=assemble(work), MPLBACKEND="Agg")
    t0 = time.time()
    for i, script in enumerate(RUN, 1):
        f = work / script
        r = subprocess.run([sys.executable, f.name], cwd=f.parent, capture_output=True, text=True, env=env)
        print(f"[{i:2d}/{len(RUN)}] {'ok' if r.returncode == 0 else 'FAILED':6s} {f.stem}  ({time.time() - t0:.0f} s)")
        if r.returncode:
            sys.exit(r.stderr[-3000:])
        for root_file, name in ROOT_OUTPUTS.items():
            if (work / "results" / root_file).exists():
                shutil.copy2(work / "results" / root_file, work / NUMBERS / name)
    # effective value of every macro, in the order the paper reads the files (later definitions win)
    defs = {name: macros(work / NUMBERS / name) for name in PAPER_ORDER if (work / NUMBERS / name).exists()}
    effective, owner = {}, {}
    for name in PAPER_ORDER:
        for k, (cmd, v) in defs.get(name, {}).items():
            effective[k] = v; owner[k] = name
    for k, base in (("NCMERRABS", "EFPCNCMERR"), ("NNERRABS", "EFPCNNERR")):   # |r| of two computed macros
        effective[k] = effective[base].lstrip("+"); owner[k] = "derived"
    computed = {}
    for name in GENERATED:
        for k, (cmd, v) in defs.get(name, {}).items():
            if k in effective and effective[k] == v and k not in computed:
                computed[k] = name
    out = ["% Macros of the paper, written by manifest.py.  One block per analysis; each block names the data it",
           "% reads.  The last block holds values copied from verification records (not recomputed here).", ""]
    for name in GENERATED:
        ks = [k for k in effective if computed.get(k) == name]
        if not ks:
            continue
        descr, folders = GENERATED[name]
        out.append(f"% ---- {descr}; data: {', '.join(folders) if folders else 'the macros above'}")
        out += ["\\newcommand{\\%s}{%s}" % (k, effective[k]) for k in ks] + [""]
    out.append("% ---- |r| of the nearest-class-mean and 1-NN error correlations above")
    out += ["\\newcommand{\\%s}{%s}" % (k, effective[k]) for k in ("NCMERRABS", "NNERRABS")] + [""]
    copied = [k for k in effective if k not in computed and owner[k] != "derived"]
    out.append("% ==== Copied from verification records, not recomputed here (data/copied_values.csv) ====")
    out += ["\\newcommand{\\%s}{%s}" % (k, effective[k]) for k in copied] + [""]
    (HERE / "numbers").mkdir(exist_ok=True)
    (HERE / "numbers" / "macros.tex").write_text("\n".join(out))
    print(f"numbers/macros.tex: {len(computed) + 2} computed macros, {len(copied)} copied")
    shutil.rmtree(work, ignore_errors=True)


SOURCES = {
# ---------------------------------------------------------------- results/imagenet/manifest_main.py
'results/imagenet/manifest_main.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../..'))
import os, json
import numpy as np, pandas as pd
from scipy.special import digamma

kap = lambda n: digamma(2 * n) - digamma(n)
OUT, ROWS = {}, []

BTAG = {1.01: 'A', 1.05: 'B', 1.10: 'C', 1.25: 'D',
        1.30: 'E', 1.40: 'F', 1.50: 'G', 1.75: 'H'}

def rec(cid, where, value, source, stat, status, cohort):
    ROWS.append(dict(claim=cid, location=where, value=value, source=source,
                     statistic=stat, status=status, cohort=cohort))

def mac(name, val, fmt='{:+.3f}'):
    OUT[name] = fmt.format(val) if not isinstance(val, str) else val

err = pd.read_csv('err5_all.csv').drop_duplicates('model')
mp = pd.read_csv('metric_pilot_222.csv')
ng = pd.read_csv('negs_full_222.csv')
od = pd.read_csv('origdesign_222.csv').merge(err, on='model')
pe = pd.read_csv('peer_222.csv')
ct = pd.read_csv('contraction.csv')
dl = pd.read_csv('delta.csv')

AUDIT = sorted(mp.model.unique())
CONTR = sorted(ct.model.unique())
pops = mp.groupby('pop').model.nunique()
mac('NAUDIT', str(len(AUDIT)), '{}')
mac('NCONTR', str(len(CONTR)), '{}')
mac('NMAIN', str(pops['main']), '{}')
mac('NNP', str(pops['NP']), '{}')
mac('NFAM', str(pops['FAM']), '{}')
mac('NCELLS', '{:,}'.format(len(mp)).replace(',', '{,}'), '{}')
mac('NCELLSNZ', '{:,}'.format((mp.direction != 'isotropic').sum()).replace(',', '{,}'), '{}')
rec('cohort.audit', 'Sec 4, App B', len(AUDIT), 'metric_pilot_222.csv', 'model count',
    'frozen', 'main+NP+FAM')
rec('cohort.contraction', 'App E', len(CONTR), 'contraction.csv', 'model count',
    'post hoc', 'main+NP')

allB = mp[mp.direction == 'extremal'].merge(err, on='model')
base = allB[allB.cond == 1.01]
rng = np.random.default_rng(0)
RANKNAME = {20: 'M', 40: 'TWOM', 80: 'FOURM'}
for n in (20, 40, 80):
    d = base[base.n == n]
    z = np.log(kap(n) / d.L_eval.values); y = np.log(d.err5.values); c = y - y.mean()
    C = float((c * z).mean()); r = float(np.corrcoef(z, y)[0, 1])
    bs = np.array([(lambda i: ((y[i] - y[i].mean()) * z[i]).mean())(
        rng.integers(0, len(d), len(d))) for _ in range(5000)])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    tag = RANKNAME[n]
    mac(f'R{tag}', r); mac(f'C{tag}', C, '{:+.4f}')
    mac(f'CI{tag}', f'[{lo:+.3f},{hi:+.3f}]', '{}')
    for p in ('main', 'NP', 'FAM'):
        s = d[d['pop'] == p]
        mac(f'R{tag}{p.upper()}', float(np.corrcoef(
            np.log(kap(n) / s.L_eval.values), np.log(s.err5.values))[0, 1]))

    L = d.L_eval.values; k = kap(n); sgn = np.sign(C)

    def outer(beta):
        lo_, hi_ = np.log(k) - np.log(L + beta), np.log(k) - np.log(L - beta)
        w = np.where(c > 0, lo_, hi_); u = np.where(c > 0, hi_, lo_)
        return (c * w).mean(), (c * u).mean()
    a_, b_ = 0.0, L.min() * (1 - 1e-9)
    for _ in range(200):
        m_ = (a_ + b_) / 2
        x, yv = outer(m_)
        if (x > 0 if sgn > 0 else yv < 0): a_ = m_
        else: b_ = m_
    mac(f'CERT{tag}', np.exp(a_), '{:.4f}')
    rec(f'assoc.{tag}', 'Sec 2, Sec 4', f'r={r:+.3f}, C={C:+.4f}, CI={lo:+.3f}..{hi:+.3f}',
        'metric_pilot_222.csv + err5_all.csv', 'Pearson r; C=mean(c_j z_j); 5000 boot',
        'post hoc', f'{len(d)} networks')
    mac(f'S{tag}', float(mp[mp.n == n].S_eval.median()), '{:.2f}')
    mac(f'MNUC{tag}', float(2 * mp[mp.n == n].S_eval.median() *
                            mp[mp.n == n].L_eval.median()), '{:.3f}')

for n in (20, 40, 80):
    for B in (1.01, 1.05, 1.10, 1.25):
        d = (allB[(allB.n == n) & (allB.cond == B)]
             .merge(ng[(ng.n == n) & (ng.cond == B)][['model', 'resp_plus', 'resp_minus']],
                    on='model'))
        z = np.log(kap(n) / d.L_eval.values); y = np.log(d.err5.values); c = y - y.mean()
        a, b = z + d.resp_plus.values, z + d.resp_minus.values
        Cm, Cp = float(np.minimum(c * a, c * b).mean()), float(np.maximum(c * a, c * b).mean())
        t = f'{RANKNAME[n]}{BTAG[round(B, 2)]}'
        mac(f'CM{t}', Cm, '{:+.4f}'); mac(f'CP{t}', Cp, '{:+.4f}')
        rec(f'audit.{RANKNAME[n]}.B{B}', 'Sec 4, App D', f'[{Cm:+.4f},{Cp:+.4f}]',
            'metric_pilot_222.csv + negs_full_222.csv', 'Eq. attainable box',
            'frozen' if B <= 1.25 else 'exploratory', f'{len(d)} networks')

for n in (1, 80):
    d0 = od[(od.n == n) & (od.cond == 1.01) & (od.direction == 'extremal')]
    z = np.log(kap(n) / d0.L_eval.values); y = np.log(d0.err5.values); c = y - y.mean()
    tag = 'PONE' if n == 1 else 'PEIGHTY'
    mac(f'R{tag}', float(np.corrcoef(z, y)[0, 1]))
    mac(f'C{tag}', float((c * z).mean()), '{:+.4f}')
    for B in sorted(od.cond.unique()):
        d = od[(od.n == n) & (od.cond == B) & (od.direction == 'extremal')]
        zz = np.log(kap(n) / d.L_eval.values); yy = np.log(d.err5.values); cc = yy - yy.mean()
        a, b = zz + d.resp_plus.values, zz + d.resp_minus.values
        Cm, Cp = float(np.minimum(cc * a, cc * b).mean()), float(np.maximum(cc * a, cc * b).mean())
        mac(f'CM{tag}{BTAG[round(B, 2)]}', Cm, '{:+.4f}')
        mac(f'CP{tag}{BTAG[round(B, 2)]}', Cp, '{:+.4f}')
    rec(f'published.{tag}', 'Sec 2, Sec 4, App D',
        f"r={np.corrcoef(z, y)[0, 1]:+.3f}", 'origdesign_222.csv + err5_all.csv',
        'Pearson r; attainable box', 'post hoc sweep; budgets >1.25 exploratory',
        f'{len(d0)} networks')

d = mp[mp.cond == 1.10]
med = d.groupby('direction').actual.apply(lambda s: float(np.abs(s).median()))
mac('RESPEXT', med['extremal'], '{:.4f}')
mac('RESPPCA', med['pca'], '{:.4f}')
mac('RESPRAND', med['random'], '{:.5f}')
mac('RATIOPCA', med['extremal'] / med['pca'], '{:.1f}')
mac('RATIORAND', med['extremal'] / med['random'], '{:.0f}')
e = mp[mp.direction == 'extremal']
mac('TRANSFER', 100 * float((np.abs(e['actual']) / (e['S_eval'] * np.log(e['cond']))).median()), '{:.0f}')
nz = mp[mp.direction != 'isotropic']
mac('SWAPNZ', 100 * float(nz.swap.median()), '{:.0f}')
mac('SWAPEXT', 100 * float(mp[(mp.direction == 'extremal') & (mp.cond == 1.10)].swap.median()), '{:.0f}')
mac('SWAPISO', '{:.0f}'.format(100 * float(mp[mp.direction == 'isotropic'].swap.max())), '{}')
mac('NCERT', '{:,}'.format(int(mp.cert_ok.sum())).replace(',', '{,}'), '{}')
rec('directions.B110', 'Sec 3, Fig 2', f"ext {med['extremal']:.4f} / pca {med['pca']:.4f} / "
    f"rand {med['random']:.5f}", 'metric_pilot_222.csv',
    'median |Delta log dhat| over 222 nets x 3 ranks', 'frozen', '222 networks')
rec('finitebound', 'Sec 3, App D', f'{int(mp.cert_ok.sum())}/{len(mp)} cells',
    'metric_pilot_222.csv', 'Eq. finite enclosure', 'frozen', '222 networks')

p = pe[pe.cond == 1.10]
ref = float(np.abs(p[(p.stat == 'ID') & (p.n == 40)].actual).median())
for s, tag in (('PR', 'PR'), ('NC1', 'SC')):
    g = p[p.stat == s]
    mac(f'PEER{tag}', float(np.abs(g.actual).median()), '{:.3f}')
    mac(f'PEER{tag}X', float(np.abs(g.actual).median()) / ref, '{:.1f}')
    mac(f'PEER{tag}T', 100 * float((np.abs(g.actual) / np.abs(g['first'])).median()), '{:.0f}')
g = p[p.stat == 'ID']
mac('PEERIDLO', 100 * float((np.abs(g[g.n == 80].actual) / np.abs(g[g.n == 80]['first'])).median()), '{:.0f}')
mac('PEERIDHI', 100 * float((np.abs(g[g.n == 20].actual) / np.abs(g[g.n == 20]['first'])).median()), '{:.0f}')
mac('PEERREF', ref, '{:.3f}')
rec('peers', 'Sec 4, App D', 'PR 0.139 (89%), scatter 0.123 (83%), dhat 0.044-0.083 (6-14%)',
    'peer_222.csv', 'median |response| at B=1.10; transfer = |actual|/|first order|',
    'post hoc', '222 networks')

for n in (20, 40, 80):
    g = ct[ct.n == n]
    eo = np.abs(g.occ_only - g.measured); ef = np.abs(g.full_local - g.measured)
    t = RANKNAME[n]
    mac(f'OCCERR{t}', float(eo.median()), '{:.3f}')
    mac(f'FULLERR{t}', float(ef.median()), '{:.3f}')
    mac(f'IMPROVED{t}', 100 * float((ef < eo).mean()), '{:.0f}')
    mac(f'RRATIO{t}', float((np.abs(g.R_n) / np.abs(g.P_n - g.P_2n)).median()), '{:.2f}')
    mac(f'MEAS{t}', float(g.measured.median()), '{:+.3f}')
    mac(f'OCCPRED{t}', float(g.occ_only.median()), '{:+.3f}')
rec('contraction', 'App E', 'median |error| 0.067->0.008 at n=m', 'contraction.csv',
    'first-order prediction at tau=-log(0.9) vs measured finite map', 'post hoc',
    f'{len(CONTR)} networks')

star = pd.DataFrame([(ds, ar, m, sd, g.loc[g.delta.idxmin(), 'n'])
                     for (ds, ar, m, sd), g in dl.groupby(['dataset', 'arch', 'm', 'seed'])],
                    columns=['ds', 'arch', 'm', 'seed', 'nstar'])
EXCL = (star.ds == 'cifar100') & (star.m == 2)
E = star[~EXCL]
slope, inter = np.polyfit(np.log(E.m), np.log(E.nstar), 1)
runs = E.groupby(['ds', 'arch', 'seed']); keys = list(runs.groups)
rng = np.random.default_rng(0)
bs = np.array([np.polyfit(*(lambda d: (np.log(d.m), np.log(d.nstar)))(
    pd.concat([runs.get_group(keys[i]) for i in rng.integers(0, len(keys), len(keys))])), 1)[0]
    for _ in range(5000)])
lo, hi = np.percentile(bs, [2.5, 97.5])
mac('SLOPE', slope, '{:.2f}')
mac('INTERCEPT', np.exp(inter), '{:.2f}')
_sl = [np.polyfit(np.log(g.m), np.log(g.nstar), 1)[0] for _, g in E.groupby(['ds', 'arch'])]
mac('SLOPELO', min(_sl), '{:.2f}'); mac('SLOPEHI', max(_sl), '{:.2f}')
mac('SLOPECI', f'[{lo:.2f},{hi:.2f}]', '{}')
mac('NRUNS', str(len(keys)), '{}')
mac('NCELLSIXTEEN', str(star.groupby(["ds", "arch", "m"]).ngroups), '{}')
mac('NEXCL', str(EXCL.groupby([star.ds, star.arch, star.m]).any().sum()), '{}')
mac('NKEPT', str(star.groupby(["ds", "arch", "m"]).ngroups
                 - int(EXCL.groupby([star.ds, star.arch, star.m]).any().sum())), '{}')
mac('MLO', str(int(dl.m.min())), '{}'); mac('MHI', str(int(dl.m.max())), '{}')
mac('MFOLD', str(int(dl.m.max() / dl.m.min())), '{}')
mac('MFITLO', str(int(E.m.min())), '{}'); mac('MFITHI', str(int(E.m.max())), '{}')
mac('MFITFOLD', str(int(E.m.max() / E.m.min())), '{}')
_g = np.array(sorted(dl.n.unique()))
mac('GRIDSTEP', float(np.median(np.diff(np.log(_g)))), '{:.2f}')
_b0 = np.polyfit(np.log(E.m.values), np.log(E.nstar.values), 1)[0]
_w = 0.0
for _tm in sorted(set(E.m)):
    for _dir in (+1, -1):
        _yy = np.log(E.nstar.values).copy(); _sel = E.m.values == _tm
        _ix = np.clip(np.searchsorted(_g, E.nstar.values[_sel]) + _dir, 0, len(_g) - 1)
        _yy[_sel] = np.log(_g[_ix])
        _w = max(_w, abs(np.polyfit(np.log(E.m.values), _yy, 1)[0] - _b0))
mac('SLOPEQUANT', _w, '{:.2f}')
mac('MLIST', ', '.join(str(int(x)) for x in sorted(dl.m.unique())), '{}')
rec('training.slope', 'Sec 2, App C', f'{slope:.2f} [{lo:.2f},{hi:.2f}]', 'delta.csv',
    'log-log regression of argmin_n Delta on m; bootstrap over training runs',
    'frozen (PREREG_DENSITY.md)', f'{len(keys)} runs, {len(E)} run-densities')

tab = []
for (ds, ar, m), g in dl.groupby(['dataset', 'arch', 'm']):
    grid = np.array(sorted(g.n.unique()))
    half = int(grid[np.argmin(np.abs(grid - m / 2))])
    four = int(grid[np.argmin(np.abs(grid - 4 * m))])
    nlo = sum(gg[gg.n == half].delta.values[0] < 0 for _, gg in g.groupby('seed'))
    nhi = sum(gg[gg.n == four].delta.values[0] > 0 for _, gg in g.groupby('seed'))
    tab.append(dict(dataset=ds, arch=ar, m=m,
                    status='excluded (m/2 at grid floor)' if (ds == 'cifar100' and m == 2)
                    else 'included',
                    n_half=half, compress=f'{nlo}/5', n_four=four,
                    within25=abs(four - 4 * m) / (4 * m) <= 0.25, expand=f'{nhi}/5'))
T = pd.DataFrame(tab)
T.to_csv('training_cells.csv', index=False)
mac('CELLPASSLO', str(sum(T.compress == '5/5')), '{}')
mac('CELLPASSHI', str(sum(T.expand == '5/5')), '{}')
mac('CELLFOURM', str(int(T.within25.sum())), '{}')

for k, v in (('DA', '2.0627'), ('DC', '2.3222'), ('DB', '2.4917'),
             ('RISEA', '+0.1185'), ('FALLB', '-0.0704'),
             ('BMID', '0.0945'), ('BMIN', '0.0173'), ('BMAX', '0.1012')):
    mac(k, v, '{}')
rec('counterexample', 'Sec 3, App A', 'dhat8 = 2.0627 < 2.3222 < 2.4917',
    'counterexample/verify_pair.py', 'exact rational squared distances',
    'analytic', 'constructed 24-point clouds')
rec('counterexample.interval', 'App A', 'ordering certified on [9,81] deg',
    'certify_rotation.py', 'Lipschitz constants + 200,001-point grid',
    'analytic', 'constructed clouds')

import json
RES = (_SUPP_ROOT + '/experiments/'
       'ansuini_support/results/')
tverr = pd.Series({d['model']: d['published_err5']
                   for d in json.load(open(RES + 'cohorts/networks.json'))})
fa = pd.read_csv('fourarm.csv')
p = fa[(fa.design == 'published') & (fa.arm == 'A')].copy()
p['err'] = p.top5_err.where(p.top5_err.notna(), p.model.map(tverr))
tvset = set(tverr.index)
p['zoo'] = ['NP' if q == 'NP' else ('TV' if m in tvset else
            ('R50' if m.startswith('resnet50.') else 'TIMM'))
            for m, q in zip(p.model, p['pop'])]
p = p[p.zoo.isin(('TV', 'TIMM', 'NP'))]
mac('NFIGONE', str(p.model.nunique()), '{}')
mac('NDRAW', str(p.draw.nunique()), '{}')
for zoo in ('TV', 'TIMM', 'NP'):
    g0 = p[p.zoo == zoo]
    mac(f'NZOO{zoo}', str(g0.model.nunique()), '{}')
    for n, tag in ((1, 'ONE'), (80, 'EIGHTY')):
        g = g0[g0.n == n]
        x = np.log(g.groupby('model').id.mean()); y = np.log(g.groupby('model').err.mean())
        ok = np.isfinite(x) & np.isfinite(y)
        mac(f'VAL{zoo}{tag}', float(np.corrcoef(x[ok], y[ok])[0, 1]))
        perdraw = [float(np.corrcoef(np.log(d.id), np.log(d.err))[0, 1])
                   for _, d in g.groupby('draw') if np.isfinite(np.log(d.id)).all()]
        mac(f'PD{zoo}{tag}', float(np.mean(perdraw)))

    prof = []
    for n in sorted(g0.n.unique()):
        g = g0[g0.n == n]
        x = np.log(g.groupby('model').id.mean()); y = np.log(g.groupby('model').err.mean())
        ok = np.isfinite(x) & np.isfinite(y)
        prof.append((n, float(np.corrcoef(x[ok], y[ok])[0, 1])))
    neg = [n for n, r in prof if r < 0]
    pos = [n for n, r in prof if r > 0]
    mac(f'CROSS{zoo}A', str(max(x for x in pos if x < min(neg))), '{}')
    mac(f'CROSS{zoo}B', str(min(neg)), '{}')
for n, tag in ((1, 'ONE'), (80, 'EIGHTY')):
    g = p[p.n == n]
    x = np.log(g.groupby('model').id.mean()); y = np.log(g.groupby('model').err.mean())
    ok = np.isfinite(x) & np.isfinite(y)
    mac(f'POOL{tag}', float(np.corrcoef(x[ok], y[ok])[0, 1]))
_diffs = [(abs(float(OUT[f'VAL{z}{t}']) - float(OUT[f'PD{z}{t}'])), z, t)
          for z in ('TV', 'TIMM', 'NP') for t in ('ONE', 'EIGHTY')]
_d, _z, _t = max(_diffs)
mac('AGGMAX', _d, '{:.3f}')
mac('AGGWORST', {'TV': 'torchvision', 'TIMM': 'timm', 'NP': 'the held-out zoo'}[_z]
    + (' at rank one' if _t == 'ONE' else ' at rank eighty'), '{}')
mac('AGGWORSTA', OUT[f'VAL{_z}{_t}'], '{}'); mac('AGGWORSTB', OUT[f'PD{_z}{_t}'], '{}')
rec('reversal.validation', 'Sec 2, Fig 1', 'per-zoo sweep, 5 validation draws',
    'fourarm.csv (design=published, arm=A)',
    'Pearson r of per-network draw averages; per-draw mean also recorded',
    'post hoc sweep', f'{p.model.nunique()} networks')

for n, tag in ((1, 'PONE'), (80, 'PEIGHTY')):
    d0 = od[(od.n == n) & (od.cond == 1.01) & (od.direction == 'extremal')]
    L = d0.L_eval.values; y = np.log(d0.err5.values); c = y - y.mean(); k = kap(n)
    sgn = np.sign((c * np.log(k / L)).mean())

    def outer(beta, L=L, c=c, k=k):
        lo_, hi_ = np.log(k) - np.log(L + beta), np.log(k) - np.log(L - beta)
        return ((c * np.where(c > 0, lo_, hi_)).mean(), (c * np.where(c > 0, hi_, lo_)).mean())
    a_, b_ = 0.0, L.min() * (1 - 1e-9)
    for _ in range(200):
        m_ = (a_ + b_) / 2
        x, yv = outer(m_)
        if (x > 0 if sgn > 0 else yv < 0): a_ = m_
        else: b_ = m_
    mac(f'CERT{tag}', np.exp(a_), '{:.4f}')
    rec(f'certificate.{tag}', 'Sec 4, Fig 3', f'B={np.exp(a_):.4f}', 'origdesign_222.csv',
        'singular-value outer bound over all admissible maps', 'analytic + measured',
        f'{len(d0)} networks')

for n in (20, 40, 80):
    g = ng[ng.n == n]
    t = RANKNAME[n]
    mac(f'OPP{t}', 100 * float((np.sign(g.resp_plus) != np.sign(g.resp_minus)).mean()), '{:.1f}')
    mac(f'ASYM{t}', float((np.abs(g.resp_plus) / np.abs(g.resp_minus)).median()), '{:.2f}')
mac('OPPALL', 100 * float((np.sign(ng.resp_plus) != np.sign(ng.resp_minus)).mean()), '{:.1f}')
rec('endpoints.shape', 'Sec 4, App D',
    'opposite sign in 96.5-100% of cells; median |d+|/|d-| 1.00-1.21',
    'negs_full_222.csv', 'per-cell signed responses', 'frozen', '222 networks')

fs = pd.read_csv('fam_sweeps.csv').merge(
    pd.read_csv('fam_baselines.csv')[['model', 'top5_err']], on='model')
fs['fam'] = ['DEEP' if ('101' in m or '152' in m) else 'SHALLOW' for m in fs.model]
for fam, g0 in fs[fs.design == 'published'].groupby('fam'):
    for n, tag in ((1, 'ONE'), (100, 'HUNDRED')):
        g = g0[g0.n == n]
        x = np.log(g.groupby('model').id.mean()); y = np.log(g.groupby('model').top5_err.mean())
        ok = np.isfinite(x) & np.isfinite(y)
        mac(f'FAM{fam}{tag}', float(np.corrcoef(x[ok], y[ok])[0, 1]))
    mac(f'NFAM{fam}', str(g0.model.nunique()), '{}')
rec('reversal.families', 'Sec 2, App C', 'both frozen ResNet families reverse on all three designs',
    'fam_sweeps.csv + fam_baselines.csv', 'Pearson r of per-network draw averages',
    'frozen', '2 x 14 recipes')

for _cid, _loc, _val, _src in [
    ('reversal.original13', 'App C', '+0.75 to -0.20, N=13', 'protocol record (cluster)'),
    ('reversal.vit', 'App C', 'positive branch fails, 22 checkpoints', 'protocol record (cluster)'),
    ('reversal.64px', 'App C', 'negative at every rank, 42 networks', 'protocol record (cluster)'),
    ('reversal.cifar100zoo', 'App C', 'positive at every rank, 66 networks', 'protocol record (cluster)'),
    ('reversal.errorrestricted', 'App C', 'TV p=0.049, TIMM fails', 'protocol record (cluster)'),
    ('reversal.r50', 'App C', '+0.59 to -0.75 stratified, 16 recipes', 'protocol record (cluster)'),
    ('reversal.localpca', 'App C', 'no reversal', 'protocol record (cluster)'),
    ('reversal.twelvedesigns', 'App C', '9 of 12 align on n/m', 'protocol record (cluster)'),
]:
    rec(_cid, _loc, _val, _src, 'carried forward, not recomputed here',
        'frozen where Table 2 says so', 'see protocol record')

gen = pd.read_csv('counterexample/generalise.csv')
mac('GENDLO', str(int(gen.d.min())), '{}'); mac('GENDHI', str(int(gen.d.max())), '{}')
mac('GENNLO', str(int(gen.N.min())), '{}'); mac('GENNHI', '{:,}'.format(int(gen.N.max())).replace(',', '{,}'), '{}')
mac('GENGAPLO', float(gen.max_half_gap.min()), '{:.3f}')
mac('GENGAPHI', float(gen.max_half_gap.max()), '{:.3f}')
mac('GENCELLS', str(len(gen)), '{}')
mac('GENDRAWS', '60', '{}')
rec('counterexample.general', 'Sec 3, App A',
    f'max half-gap {gen.max_half_gap.min():.3f}-{gen.max_half_gap.max():.3f} over N={gen.N.min()}-{gen.N.max()}, d=2-32',
    'counterexample/generalise_final.py -> generalise.csv',
    'largest attainable half-gap over 60 random class-mean configurations per cell',
    'post hoc (answers a review objection)', 'constructed clouds')

import glob as _glob
occ = pd.concat([pd.read_csv(f) for f in _glob.glob('purity/occ_*.csv')], ignore_index=True)
oc = occ.merge(err, on='model'); oc['z'] = np.log(oc.dhat); oc['y'] = np.log(oc.err5)
oc['zoo'] = ['NP' if q == 'NP' else ('FAM' if q == 'FAM' else
             ('TV' if m in tvset else 'TIMM')) for m, q in zip(oc.model, oc['pop'])]

def _partial(g):
    X = np.column_stack([np.ones(len(g)), g.P_n, g.P_2n])
    r = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
    return float(np.corrcoef(r(g.z.values), r(g.y.values))[0, 1])

for n, tag in ((1, 'ONE'), (80, 'EIGHTY')):
    g = oc[oc.n == n]
    mac(f'PUR{tag}', float(np.corrcoef(g.z, g.P_n)[0, 1]))
    mac(f'PURRSQ{tag}', float(np.corrcoef(g.z, g.P_n)[0, 1] ** 2), '{:.3f}')
    mac(f'PURERR{tag}', float(np.corrcoef(g.P_n, g.y)[0, 1]))
    mac(f'PURPART{tag}', _partial(g))
    mac(f'PURMEAN{tag}', float(g.P_n.mean()), '{:.3f}')
_lo = min(float(np.corrcoef(g.z, g.P_n)[0, 1]) for _, g in oc.groupby('n'))
_hi = max(float(np.corrcoef(g.z, g.P_n)[0, 1]) for _, g in oc.groupby('n'))
mac('PURLO', _hi); mac('PURHI', _lo)
_z = [(z, float(np.corrcoef(g.z, g.P_n)[0, 1]) ** 2) for z, g in oc[oc.n == 1].groupby('zoo')]
mac('PURRSQZOOLO', min(v for _, v in _z), '{:.3f}')
mac('PURRSQZOOHI', max(v for _, v in _z), '{:.3f}')
mac('NPURZOO', str(len(_z)), '{}')
mac('NPUR', str(oc.model.nunique()), '{}')
rec('mechanism.purity', 'Sec 2',
    'r(log dhat_n, P_n) = -0.94 at n=1 and -0.59 at n=80; partial given (P_n,P_2n) '
    'turns +0.79 into -0.28 at rank one',
    'purity/occ_*.csv (occupancy_sweep.py)',
    'Pearson r across networks; partial r by residualising on P_n and P_2n',
    'post hoc', f'{oc.model.nunique()} networks')

for k, v in (('MNULLA', '0.265'), ('MNULLB', '0.490'), ('MNULLC', '0.631'), ('MNULLD', '0.750'),
             ('MNULLDA', '128'), ('MNULLDB', '512'), ('MNULLDC', '1024'), ('MNULLDD', '2048')):
    mac(k, v, '{}')
rec('mismatch.null', 'App D', 'isotropic null 0.265/0.490/0.631/0.750 at D=128/512/1024/2048, '
    'N=2000; measured 0.486/0.382/0.404', 'mnull.py', 'mean ||M_n||_* over 3 draws',
    'post hoc (answers a review objection)', 'simulated')

import glob as _g2
pur = pd.concat([pd.read_csv(f) for f in _g2.glob('purity/pur_[0-9]*.csv')], ignore_index=True)
pur = pur.merge(err, on='model'); pur['z'] = np.log(pur.dhat); pur['y'] = np.log(pur.err5)
MM = {'one_per_class': 1, 'two_per_class': 2, 'four_per_class': 4, 'strat_K100_m20': 20}
NN = {'one_per_class': 1000, 'two_per_class': 1000, 'four_per_class': 1000,
      'strat_K100_m20': 2000}
pur['m'] = pur.design.map(MM)
_p = []
for des, g0 in pur.groupby('design'):
    for n, g in g0.groupby('n'):
        if g.model.nunique() < 30: continue
        _p.append(dict(design=des, m=MM[des], N=NN[des], n=n, ratio=n / MM[des],
                       r=float(np.corrcoef(g.z, g.y)[0, 1])))
PC = pd.DataFrame(_p)

def _fit(x, y, k=6):
    A = np.column_stack([np.ones(len(x))] + [x ** j for j in range(1, k + 1)])
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    return 1 - (y - A @ b).var() / y.var()

mac('MCRSQNM', _fit(np.log(PC.ratio.values), PC.r.values), '{:.3f}')
mac('MCRSQN', _fit(np.log(PC.n.values), PC.r.values), '{:.3f}')
_q = PC[PC.N == 1000]
mac('MCRSQNMMATCH', _fit(np.log(_q.ratio.values), _q.r.values), '{:.3f}')
mac('MCRSQNMATCH', _fit(np.log(_q.n.values), _q.r.values), '{:.3f}')
mac('MCPLATLO', float(PC[PC.ratio <= 0.6].r.min()))
mac('MCPLATHI', float(PC[PC.ratio <= 0.6].r.max()))
mac('MCNEGLO', float(PC[PC.ratio >= 3].r.max()))
mac('MCNEGHI', float(PC[PC.ratio >= 3].r.min()))
_cr = []
for des, g in PC.groupby('design'):
    s2 = g.sort_values('ratio'); v, rt = s2.r.values, s2.ratio.values
    for i in range(len(v) - 1):
        if v[i] > 0 >= v[i + 1]:
            _cr.append(rt[i] + (0 - v[i]) / (v[i + 1] - v[i]) * (rt[i + 1] - rt[i])); break
mac('MCCROSSLO', min(_cr), '{:.2f}'); mac('MCCROSSHI', max(_cr), '{:.2f}')
mac('MCARMS', str(PC.design.nunique()), '{}')
mac('MCMLO', str(int(PC.m.min())), '{}'); mac('MCMHI', str(int(PC.m.max())), '{}')
mac('MCN', str(int(pur.model.nunique())), '{}')
mac('MCPURZERO', f"{np.corrcoef(*(lambda g: (g.z, g.y))(pur[(pur.design=='one_per_class')&(pur.n==1)]))[0,1]:+.3f}", '{}')
rec('mechanism.master', 'Sec 2, Fig 1',
    'r vs rank collapses on n/m: R2 0.93 against 0.58 in n; by design at matched N',
    'purity/pur_*.csv (purity_intervention.py)',
    'Pearson r per design and rank; quartic fit in log(n/m) vs log(n)',
    'frozen design, post hoc analysis', f'{pur.model.nunique()} networks')

_tr = []
for (ds, ar), g0 in dl.groupby(['dataset', 'arch']):
    g = g0.groupby(['m', 'n']).delta.median().reset_index()
    _tr.append((_fit(np.log(g.n / g.m), g.delta.values), _fit(np.log(g.n), g.delta.values)))
mac('TRRSQNMLO', min(a for a, _ in _tr), '{:.2f}'); mac('TRRSQNMHI', max(a for a, _ in _tr), '{:.2f}')
mac('TRRSQNLO', min(b for _, b in _tr), '{:.2f}'); mac('TRRSQNHI', max(b for _, b in _tr), '{:.2f}')
rec('mechanism.master.training', 'Sec 2', 'training change-curve collapses on n/m too',
    'delta.csv', 'quartic fit in log(n/m) vs log(n), per family', 'post hoc', '20 runs')

import glob as _g3
_ex = [f for f in _g3.glob('negsfast_*.csv')]
if _ex:
    ext = pd.concat([pd.read_csv(f) for f in _ex], ignore_index=True).merge(err, on='model')
    BT2 = {1.30: 'E', 1.40: 'F', 1.50: 'G'}
    _rng = np.random.default_rng(0)
    for n in (40, 80):
        for B in sorted(ext.cond.unique()):
            d = ext[(ext.n == n) & (ext.cond == B)]
            z = np.log(kap(n) / d.L_eval.values); y = np.log(d.err5.values); c = y - y.mean()
            a, b = z + d.resp_plus.values, z + d.resp_minus.values
            Cm = float(np.minimum(c * a, c * b).mean()); Cp = float(np.maximum(c * a, c * b).mean())
            t = f'{RANKNAME[n]}{BT2[round(B, 2)]}'
            mac(f'CM{t}', Cm, '{:+.4f}'); mac(f'CP{t}', Cp, '{:+.4f}')
            hits = 0
            for _ in range(4000):
                i = _rng.integers(0, len(d), len(d))
                yy = y[i]; cc = yy - yy.mean(); zz = z[i]
                aa, bb = zz + d.resp_plus.values[i], zz + d.resp_minus.values[i]
                if np.minimum(cc * aa, cc * bb).mean() < 0 < np.maximum(cc * aa, cc * bb).mean():
                    hits += 1
            mac(f'PJ{t}', hits / 4000, '{:.2f}')
    mac('NEXTMODELS', str(ext.model.nunique()), '{}')
    rec('audit.extension', 'Sec 4, App D',
        'sign change attained: B=1.30 at n=2m, B=1.40 at n=4m, on 222 networks',
        'negs_ext/negs_fast_val.py -> negsfast_*.csv',
        'attainable box; 4000-resample cohort bootstrap of the joint event',
        'EXPLORATORY: budget list extended after the declared grid returned nothing',
        '222 networks')

if _ex:
    for n in (40, 80):
        for B, tg in ((1.30, 'E'), (1.40, 'F'), (1.50, 'G')):
            d = ext[(ext.n == n) & (ext.cond == B)]
            z = np.log(kap(n) / d.L_eval.values); y = np.log(d.err5.values); c = y - y.mean()
            blind = max(float((c * (z + d.resp_plus.values)).mean()),
                        float((c * (z + d.resp_minus.values)).mean()))
            mac(f'BLIND{RANKNAME[n]}{tg}', blind, '{:+.4f}')
            mac(f'TRC{RANKNAME[n]}{tg}', 100 * float((d.L_eval > np.log(B) ** 2 / 4).mean()), '{:.0f}')
    rec('audit.labelblind', 'Sec 4',
        'a label-blind rule (same sign for every network) does not cross at any budget tested; '
        'best is -0.0130 at n=2m, B=1.50',
        'negsfast_*.csv', 'C under one signed rule applied to all networks',
        'post hoc (answers a review objection)', '222 networks')

import glob as _g4
cen = pd.concat([pd.read_csv(f) for f in _g4.glob('mech/cen_*.csv')], ignore_index=True).merge(err, on='model')
CG = cen.groupby(['model', 'n']).agg(dhat=('dhat', 'mean'), dhat0=('dhat0', 'mean'),
                                     tight=('tight', 'mean'), cent_cv=('cent_cv', 'mean'),
                                     P_n=('P_n', 'mean'), err5=('err5', 'first')).reset_index()

def _part(y, x, Z):
    Z = np.column_stack([np.ones(len(y))] + list(Z))
    r = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return float(np.corrcoef(r(y), r(x))[0, 1])

RN = {1: 'ONE', 10: 'TEN', 20: 'TWENTY', 40: 'FORTY', 80: 'EIGHTY', 160: 'ONESIXTY'}
for n, tg in RN.items():
    s2 = CG[CG.n == n]
    if not len(s2): continue
    a = np.log(s2.dhat.values); y = np.log(s2.err5.values)
    t = s2.tight.values; c = s2.cent_cv.values
    ok = np.isfinite(a) & np.isfinite(y) & np.isfinite(t) & np.isfinite(c)
    mac(f'RD{tg}', float(np.corrcoef(a[ok], y[ok])[0, 1]))
    mac(f'RTIGHT{tg}', float(np.corrcoef(a[ok], t[ok])[0, 1]))
    mac(f'RCV{tg}', float(np.corrcoef(a[ok], c[ok])[0, 1]))
    mac(f'PTIGHT{tg}', _part(a[ok], y[ok], [t[ok]]))
    b = s2.dhat0.values
    ok2 = ok & np.isfinite(b) & (b > 0)
    if ok2.sum() > 20:
        lb = np.log(b[ok2])
        mac(f'RCEN{tg}', float(np.corrcoef(a[ok2], lb)[0, 1]))
        mac(f'RCENERR{tg}', float(np.corrcoef(lb, y[ok2])[0, 1]))
mac('NCEN', str(CG.model.nunique()), '{}')
rec('mechanism.readouts', 'Sec 3',
    'below m the estimate reads tightness (r=+0.83 at n=1, partial with error -0.10); '
    'above m it is a centroid-only readout (r=+0.85 at n=80, and -0.74 with error)',
    'mech/cen_*.csv (centroid_read.py)',
    'Pearson r across networks, draws averaged; partial by residualising',
    'post hoc', f'{CG.model.nunique()} networks')

pk = pd.concat([pd.read_csv(f) for f in _g4.glob('mech/purK_*.csv')], ignore_index=True)
ARM = {'one_per_class': (1000, 1), 'two_per_class': (500, 2), 'four_per_class': (250, 4),
       'strat_K100_m20': (100, 20), 'K50_m20': (50, 20), 'K200_m5': (200, 5)}
AL = pd.concat([pk, pur.drop(columns=[c for c in ('err5','z','y','m') if c in pur.columns])],
                ignore_index=True).merge(err, on='model')
_cr = {}
for des, g0 in AL.groupby('design'):
    prof = []
    for n, g in g0.groupby('n'):
        if g.model.nunique() < 30: continue
        z = np.log(g.groupby('model').dhat.mean()); yy = np.log(g.groupby('model').err5.mean())
        prof.append((n, float(np.corrcoef(z, yy)[0, 1])))
    prof.sort()
    for i in range(len(prof) - 1):
        if prof[i][1] > 0 >= prof[i + 1][1]:
            t2 = prof[i][1] / (prof[i][1] - prof[i + 1][1])
            _cr[des] = float(np.exp(np.log(prof[i][0]) + t2 * (np.log(prof[i + 1][0]) - np.log(prof[i][0]))))
            break
TAG = {'one_per_class': 'A', 'two_per_class': 'B', 'four_per_class': 'C',
       'K200_m5': 'D', 'K50_m20': 'E', 'strat_K100_m20': 'F'}
for des, v in _cr.items():
    mac(f'XSTAR{TAG[des]}', v, '{:.2f}')
    mac(f'XRATIO{TAG[des]}', v / ARM[des][1], '{:.2f}')
mac('XRATLO', min(v / ARM[d2][1] for d2, v in _cr.items()), '{:.2f}')
mac('XRATHI', max(v / ARM[d2][1] for d2, v in _cr.items()), '{:.2f}')
mac('XKLO', str(min(ARM[d2][0] for d2 in _cr)), '{}')
mac('XKHI', str(max(ARM[d2][0] for d2 in _cr)), '{}')
rec('mechanism.crossings', 'Sec 3',
    'crossing tracks m over a twentyfold range while K runs 50-1000; n*/m in [0.99, 2.11]',
    'mech/purK_*.csv + purity/pur_*.csv', 'log-interpolated zero of the correlation profile',
    'post hoc', '222 networks, six fixed-N arms')

_m = np.array([ARM[d3][1] for d3 in _cr]); _nn = np.array([_cr[d3] for d3 in _cr])
_b, _a = np.polyfit(np.log(_m), np.log(_nn), 1)
_rs = np.log(_nn) - (_a + _b * np.log(_m))
_se = np.sqrt((_rs ** 2).sum() / (len(_m) - 2) / ((np.log(_m) - np.log(_m).mean()) ** 2).sum())
mac('XEXP', _b, '{:.2f}')
mac('XEXPCI', f'[{_b-1.96*_se:.2f},{_b+1.96*_se:.2f}]', '{}')
rec('mechanism.exponent', 'Sec 3', f'n* ~ m^{_b:.2f} across networks vs 1.02 along training',
    'mech/purK_*.csv + purity/pur_*.csv + delta.csv', 'log-log fit of crossing on m',
    'post hoc', 'six fixed-N arms')

b0 = mp[(mp.direction == 'extremal') & (mp.cond == 1.01)].merge(err, on='model')
b0['fam'] = b0.model.str.split('.').str[0].str.split('_').str[0]
_rg = np.random.default_rng(0)
for n, tg in ((40, 'TWOM'), (80, 'FOURM')):
    d4 = b0[b0.n == n]
    z4 = np.log(kap(n) / d4.L_eval.values); y4 = np.log(d4.err5.values)
    fams = d4.fam.values; uf = np.unique(fams)
    fb = []
    for _ in range(3000):
        idx = np.concatenate([np.where(fams == f)[0] for f in _rg.choice(uf, len(uf), replace=True)])
        if len(idx) > 10: fb.append(np.corrcoef(z4[idx], y4[idx])[0, 1])
    lo4, hi4 = np.percentile(fb, [2.5, 97.5])
    mac(f'FAMCI{tg}', f'[{lo4:+.2f},{hi4:+.2f}]', '{}')
    nb4 = [np.corrcoef(z4[i], y4[i])[0, 1]
           for i in (_rg.integers(0, len(d4), len(d4)) for _ in range(4000))]
    mac(f'NETCIR{tg}', f'[{np.percentile(nb4, 2.5):+.2f},{np.percentile(nb4, 97.5):+.2f}]', '{}')
    loo = [np.corrcoef(z4[fams != f], y4[fams != f])[0, 1] for f in uf if (fams != f).sum() > 10]
    mac(f'LOFO{tg}', f'[{min(loo):+.2f},{max(loo):+.2f}]', '{}')
mac('NFAMGRP', str(b0.fam.nunique()), '{}')
rec('dependence.family', 'Sec 2, App B',
    'negative branch survives family-level resampling and leave-one-family-out',
    'metric_pilot_222.csv', 'bootstrap over name-prefix families; LOFO range',
    'post hoc (answers a review objection)', '222 networks, 106 families')

_PP = []
for des, g5 in AL.groupby('design'):
    for n, g6 in g5.groupby('n'):
        if g6.model.nunique() < 30: continue
        z6 = np.log(g6.groupby('model').dhat.mean()); y6 = np.log(g6.groupby('model').err5.mean())
        _PP.append((ARM[des][1], ARM[des][0], n, float(np.corrcoef(z6, y6)[0, 1])))
_PP = np.array(_PP)
_mm, _KK, _nn2, _rr = _PP[:, 0], _PP[:, 1], _PP[:, 2], _PP[:, 3]
mac('CLPN', _fit(np.log(_nn2), _rr), '{:.3f}')
mac('CLPNM', _fit(np.log(_nn2 / _mm), _rr), '{:.3f}')
mac('CLPNK', _fit(np.log(_nn2 * _KK), _rr), '{:.3f}')
_best = max(np.linspace(0.4, 1.4, 101), key=lambda a5: _fit(np.log(_nn2) - a5 * np.log(_mm), _rr))
mac('CLPBESTA', _best, '{:.2f}')
mac('CLPBEST', _fit(np.log(_nn2) - _best * np.log(_mm), _rr), '{:.3f}')
rec('mechanism.abscissa', 'Sec 3',
    f'n/m^{_best:.2f} collapses best (R2 {_fit(np.log(_nn2)-_best*np.log(_mm),_rr):.3f}) vs n/m '
    f'{_fit(np.log(_nn2/_mm),_rr):.3f} vs n*K {_fit(np.log(_nn2*_KK),_rr):.3f} vs n {_fit(np.log(_nn2),_rr):.3f}',
    'mech/purK_*.csv + purity/pur_*.csv', 'degree-6 polynomial in the log abscissa, same family',
    'post hoc (answers a review objection)', '222 networks, six arms')

_kmf = _g4.glob('mech/purkm_*.csv') + _g4.glob('sweeps/purgrid_[0-9]*.csv')
if _kmf:
    km = pd.concat([pd.read_csv(f) for f in _kmf], ignore_index=True).merge(err, on='model')
    KM2 = {'K100_m10': (100, 10), 'K50_m10': (50, 10), 'K25_m20': (25, 20), 'K200_m10': (200, 10)}
    for _d in km.design.unique():
        if _d not in KM2: KM2[_d] = (int(_d.split('_')[0][1:]), int(_d.split('_')[1][1:]))
    for des, g7 in km.groupby('design'):
        prof = []
        for n, g8 in g7.groupby('n'):
            if g8.model.nunique() < 20: continue
            z8 = np.log(g8.groupby('model').dhat.mean()); y8 = np.log(g8.groupby('model').err5.mean())
            prof.append((n, float(np.corrcoef(z8, y8)[0, 1])))
        prof.sort()
        for i in range(len(prof) - 1):
            if prof[i][1] > 0 >= prof[i + 1][1]:
                t9 = prof[i][1] / (prof[i][1] - prof[i + 1][1])
                _cr[des] = float(np.exp(np.log(prof[i][0]) + t9 *
                                        (np.log(prof[i + 1][0]) - np.log(prof[i][0]))))
                break
        ARM[des] = KM2[des]
    _K = np.array([ARM[d9][0] for d9 in _cr], float)
    _M = np.array([ARM[d9][1] for d9 in _cr], float)
    _N9 = np.array([_cr[d9] for d9 in _cr], float)
    _X = np.column_stack([np.ones(len(_M)), np.log(_M), np.log(_K)])
    _bb, *_ = np.linalg.lstsq(_X, np.log(_N9), rcond=None)
    _rr9 = np.log(_N9) - _X @ _bb
    _s2 = (_rr9 ** 2).sum() / (len(_M) - 3)
    _sd = np.sqrt(np.diag(_s2 * np.linalg.inv(_X.T @ _X)))
    mac('KMEXPM', _bb[1], '{:.2f}')
    mac('KMEXPMCI', f'[{_bb[1]-1.96*_sd[1]:.2f},{_bb[1]+1.96*_sd[1]:.2f}]', '{}')
    mac('KMEXPK', _bb[2], '{:.2f}')
    mac('KMEXPKCI', f'[{_bb[2]-1.96*_sd[2]:.2f},{_bb[2]+1.96*_sd[2]:.2f}]', '{}')
    mac('KMRSQ', 1 - _rr9.var() / np.log(_N9).var(), '{:.3f}')
    mac('KMNARMS', str(len(_cr)), '{}')
    mac('KMCOLL', float(np.corrcoef(np.log(_M), np.log(_K))[0, 1]), '{:+.2f}')
    mac('KMPRED', _bb[1] - _bb[2], '{:.2f}')
    for d9, tg9 in (('K50_m10', 'A'), ('K100_m10', 'B'), ('K200_m10', 'C'), ('K25_m20', 'D')):
        if d9 in _cr:
            mac(f'KMSTAR{tg9}', _cr[d9], '{:.2f}')
    rec('mechanism.mk', 'Sec 3',
        f'joint fit n* ~ m^{_bb[1]:.2f} K^{_bb[2]:.2f} over {len(_cr)} arms, R2 {1-_rr9.var()/np.log(_N9).var():.3f}',
        'mech/purkm_*.csv + mech/purK_*.csv + purity/pur_*.csv',
        'log-log regression of the crossing on m and K jointly',
        'post hoc (answers a review objection)', '222 networks, ten arms')

from scipy.stats import spearmanr as _sp
_tc = 'mech/train_cen.csv'
if os.path.exists(_tc):
    tc = pd.read_csv(_tc)
    for n, tg in ((20, 'TWENTY'), (40, 'FORTY'), (80, 'EIGHTY')):
        g9 = tc[(tc.n == n) & tc.dhat0.notna()]
        rs = [_sp(np.log(gg.dhat), np.log(gg.dhat0)).statistic
              for _, gg in g9.groupby('run') if len(gg) >= 5]
        if len(rs) >= 2:
            mac(f'TRSP{tg}', float(np.median(rs)))
            mac(f'TRSPIQR{tg}', f'[{np.percentile(rs,25):+.2f},{np.percentile(rs,75):+.2f}]', '{}')
        re9 = [_sp(np.log(gg.dhat0), gg.test_err).statistic
               for _, gg in g9.groupby('run') if len(gg) >= 5]
        if re9: mac(f'TRCENERR{tg}', float(np.median(re9)))
    _fl = []
    for _, gg in tc[tc.n == 1].groupby('run'):
        gg = gg.sort_values('epoch')
        _fl.append((gg.cent_cv.iloc[0], gg.cent_cv.iloc[-1],
                    _sp(gg.cent_cv, gg.test_err).statistic,
                    _sp(gg.tight, gg.test_err).statistic))
    _fl = np.array(_fl)
    mac('TRCVFIRST', float(np.median(_fl[:, 0])), '{:.2f}')
    mac('TRCVLAST', float(np.median(_fl[:, 1])), '{:.2f}')
    mac('TRCVERR', float(np.median(_fl[:, 2])))
    mac('TRTIGHTERR', float(np.median(_fl[:, 3])))
    mac('TRRUNS', str(tc.run.nunique()), '{}')
    rec('mechanism.training', 'Sec 3, Fig 2D',
        'within-run Spearman(measured, residual-free) rises to +0.96 at 4m; centroid CV falls '
        '0.46 -> 0.11 and tracks test error at +0.99',
        'mech/train_cen.csv', 'Spearman within each of 20 runs, median over runs',
        'post hoc', '20 training runs')

_tt = cen.groupby('model').tight.mean().rename('tight')
_g1 = (pur[(pur.design == 'one_per_class') & (pur.n == 1)].groupby('model')
       .agg(dhat=('dhat', 'mean')).join(_tt).join(err.set_index('model')).dropna())
_a1 = np.log(_g1.dhat.values); _t1 = _g1.tight.values; _y1 = np.log(_g1.err5.values)
mac('MONETIGHT', float(np.corrcoef(_a1, _t1)[0, 1]))
mac('MONEERR', float(np.corrcoef(_a1, _y1)[0, 1]))
_X1 = np.column_stack([np.ones(len(_g1)), _t1])
_r1 = lambda v: v - _X1 @ np.linalg.lstsq(_X1, v, rcond=None)[0]
mac('MONEPART', float(np.corrcoef(_r1(_a1), _r1(_y1))[0, 1]))
rec('mechanism.monearm', 'Sec 3',
    'on the m=1 arm (no classmates at all) the tightness readout is +0.93 and the partial given it '
    'is -0.21', 'purity/pur_*.csv + mech/cen_*.csv', 'Pearson r across networks',
    'post hoc (answers a review objection)', '222 networks')

try:
    _nets = json.load(open(RES + 'cohorts/networks.json'))
    _D = pd.Series({d['model']: d.get('dim', d.get('D', np.nan)) for d in _nets}).rename('D')
    for n, tg in ((1, 'ONE'), (80, 'EIGHTY')):
        _gw = (cen[cen.n == n].groupby('model').agg(dhat=('dhat', 'mean'))
               .join(err.set_index('model')).join(_D).dropna())
        _aw = np.log(_gw.dhat.values); _yw = np.log(_gw.err5.values); _dw = np.log(_gw.D.values)
        _Xw = np.column_stack([np.ones(len(_gw)), _dw])
        _rw = lambda v: v - _Xw @ np.linalg.lstsq(_Xw, v, rcond=None)[0]
        mac(f'WID{tg}', float(np.corrcoef(_aw, _yw)[0, 1]))
        mac(f'WIDPART{tg}', float(np.corrcoef(_rw(_aw), _rw(_yw))[0, 1]))
        mac(f'WIDN{tg}', str(len(_gw)), '{}')
    mac('WIDLO', str(int(_D.min())), '{}'); mac('WIDHI', str(int(_D.max())), '{}')
    rec('control.width', 'Sec 3', 'partialling log D leaves both associations unchanged',
        'networks.json + mech/cen_*.csv', 'partial correlation on log feature width',
        'post hoc (answers a review objection)', '51 networks with width recorded')
except Exception as _e:
    pass

if _kmf:
    _NN2 = _K * _M
    _Xo = np.column_stack([np.ones(len(_M)), np.log(_M), np.log(_NN2)])
    _bo, *_ = np.linalg.lstsq(_Xo, np.log(_N9), rcond=None)
    _ro = np.log(_N9) - _Xo @ _bo
    _so = np.sqrt(np.diag((_ro ** 2).sum() / (len(_M) - 3) * np.linalg.inv(_Xo.T @ _Xo)))
    mac('ORTHM', _bo[1], '{:.2f}')
    mac('ORTHMCI', f'[{_bo[1]-1.96*_so[1]:.2f},{_bo[1]+1.96*_so[1]:.2f}]', '{}')
    mac('ORTHN', _bo[2], '{:.2f}')
    mac('ORTHNCI', f'[{_bo[2]-1.96*_so[2]:.2f},{_bo[2]+1.96*_so[2]:.2f}]', '{}')
    mac('ORTHSEM', _so[1], '{:.3f}')
    mac('KMSEM', _sd[1], '{:.3f}')
    import itertools as _it
    _wm = []
    for _m0 in sorted(set(_M)):
        _ix = [i for i in range(len(_M)) if _M[i] == _m0]
        for i, j in _it.combinations(_ix, 2):
            if _K[i] == _K[j]: continue
            lo2, hi2 = (i, j) if _K[i] < _K[j] else (j, i)
            _wm.append(np.log(_N9[hi2] / _N9[lo2]) / np.log(_K[hi2] / _K[lo2]))
    _wk = []
    for _k0 in sorted(set(_K)):
        _ix = [i for i in range(len(_K)) if _K[i] == _k0]
        for i, j in _it.combinations(_ix, 2):
            if _M[i] == _M[j]: continue
            lo2, hi2 = (i, j) if _M[i] < _M[j] else (j, i)
            _wk.append(np.log(_N9[hi2] / _N9[lo2]) / np.log(_M[hi2] / _M[lo2]))
    mac('WKLIST', ', '.join(f'${v:+.2f}$' for v in sorted(_wk)), '{}'); mac('WKN', str(len(_wk)), '{}')
    mac('WKLO', min(_wk), '{:+.2f}'); mac('WKHI', max(_wk), '{:+.2f}'); mac('WKMED', float(np.median(_wk)), '{:+.2f}'); mac('WMMED', float(np.median(_wm)), '{:+.2f}')
    mac('KMKLO', str(int(_K.min())), '{}'); mac('KMKHI', str(int(_K.max())), '{}'); mac('KMMLO', str(int(_M.min())), '{}'); mac('KMMHI', str(int(_M.max())), '{}')
    mac('WMLIST', ', '.join(f'${v:+.2f}$' for v in sorted(_wm)), '{}')
    mac('WMLO', min(_wm), '{:+.2f}'); mac('WMHI', max(_wm), '{:+.2f}')
    mac('WMN', str(len(_wm)), '{}')
    _ratio = _N9 / _M
    mac('RATLOALL', float(_ratio.min()), '{:.2f}'); mac('RATHIALL', float(_ratio.max()), '{:.2f}')
    rec('mechanism.mk.basis', 'Sec 3',
        f'same fit: m exponent {_bb[1]:.2f} in the (m,K) basis but {_bo[1]:.2f} {[round(_bo[1]-1.96*_so[1],2),round(_bo[1]+1.96*_so[1],2)]} '
        f'in the orthogonal (m,N) basis, which excludes 1',
        'mech/purkm_*.csv + purity/pur_*.csv',
        'OLS in two equivalent bases; K and N are not separable by this design',
        'post hoc (answers a review objection)', 'ten arms')

pd.DataFrame(ROWS).to_csv('manifest.csv', index=False)

from scipy.stats import spearmanr as _sp2
_rng7 = np.random.default_rng(7)
def _rci(a, b, B=3000):
    ok = np.isfinite(a) & np.isfinite(b); a, b = a[ok], b[ok]; n = len(a)
    bs = [np.corrcoef(a[i], b[i])[0, 1] for i in (_rng7.integers(0, n, n) for _ in range(B))]
    return float(np.corrcoef(a, b)[0, 1]), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
def _r(a, b):
    ok = np.isfinite(a) & np.isfinite(b); return float(np.corrcoef(a[ok], b[ok])[0, 1])
_E = err.set_index('model').err5

res = pd.concat([pd.read_csv(f) for f in _g4.glob('sweeps/res_*.csv')], ignore_index=True)
RG = res.groupby(['model', 'pop', 'n']).agg(z_res=('z_res', 'mean'), z_full=('z_full', 'mean')).reset_index()
RG['y'] = np.log(RG.model.map(_E))
RNW = {1: 'ONE', 2: 'TWO', 3: 'THREE', 4: 'FOUR', 5: 'FIVE', 7: 'SEVEN', 9: 'NINE'}
for n, g in RG.groupby('n'):
    t = RNW[int(n)]
    a = _rci(g.z_full.values, g.z_res.values); b = _rci(g.z_res.values, g.y.values)
    mac(f'RRES{t}', a[0]); mac(f'RRES{t}CI', f'[{a[1]:+.2f},{a[2]:+.2f}]', '{}')
    mac(f'RRESERR{t}', b[0]); mac(f'RRESERR{t}CI', f'[{b[1]:+.2f},{b[2]:+.2f}]', '{}')
    mac(f'RFULLERR{t}', _r(g.z_full.values, g.y.values))
    mac(f'RESGAP{t}', float(np.median(g.z_full - g.z_res)), '{:.2f}')
_pp = [_r(gg.z_full.values, gg.z_res.values) for _, gg in RG[RG.n == 1].groupby('pop')]
mac('RRESPOPLO', min(_pp)); mac('RRESPOPHI', max(_pp))
mac('NRES', str(RG.model.nunique()), '{}')
rec('readout.residual', 'Sec 3, Fig 3', 'per-class residual clouds alone reproduce the estimate at r=0.97 (n=1) .. 0.92 (n=9)',
    'sweeps/res_*.csv (residual_only.py)', 'Pearson r across networks, 3 draws averaged; 3000-resample CI', 'post hoc', f'{RG.model.nunique()} networks')

eq = pd.concat([pd.read_csv(f) for f in _g4.glob('sweeps/eq_*.csv')], ignore_index=True)
EG = eq.groupby(['model', 'design', 'n']).agg(z=('z', 'mean'), z_eq=('z_eq', 'mean'), tau=('tau', 'mean'),
                                             P=('P_n', 'mean'), Peq=('P_n_eq', 'mean')).reset_index()
EG['y'] = np.log(EG.model.map(_E))
EQN = {1: 'ONE', 2: 'TWO', 5: 'FIVE', 10: 'TEN', 15: 'FIFTEEN', 20: 'TWENTY', 30: 'THIRTY', 40: 'FORTY', 80: 'EIGHTY'}
_s = EG[EG.design == 'strat_K100_m20']
mac('EQTAULO', float(_s.tau.min()), '{:.2f}'); mac('EQTAUHI', float(_s.tau.max()), '{:.2f}')
for n, g in _s.groupby('n'):
    if int(n) not in EQN: continue
    t = EQN[int(n)]
    mac(f'EQERR{t}', _r(g.z.values, g.y.values)); mac(f'EQERR{t}AFT', _r(g.z_eq.values, g.y.values))
    mac(f'EQZZ{t}', _r(g.z.values, g.z_eq.values))
_t2 = EG[EG.design == 'two_per_class']
for n, g in _t2.groupby('n'):
    if int(n) in (1, 2):
        t = EQN[int(n)]
        mac(f'EQTWOERR{t}', _r(g.z.values, g.y.values)); mac(f'EQTWOERR{t}AFT', _r(g.z_eq.values, g.y.values))
        mac(f'EQTWOP{t}', float(g.P.mean()), '{:.2f}'); mac(f'EQTWOP{t}AFT', float(g.Peq.mean()), '{:.2f}')
rec('readout.rescale', 'Sec 3', 'rescaling every network to one spread ratio leaves n<m nearly unchanged and sharpens n=m to -0.76',
    'sweeps/eq_*.csv (equalise_tight.py)', 'Pearson r with log error before/after', 'post hoc', '222 networks')

for n, tg in ((20, 'TWENTY'), (40, 'FORTY'), (80, 'EIGHTY'), (160, 'ONESIXTY')):
    s2 = CG[(CG.n == n) & CG.dhat0.notna() & (CG.dhat0 > 0)]
    a = _rci(np.log(s2.dhat.values), np.log(s2.dhat0.values)); b = _rci(np.log(s2.dhat0.values), np.log(s2.err5.values))
    mac(f'RCEN{tg}CI', f'[{a[1]:+.2f},{a[2]:+.2f}]', '{}'); mac(f'RCENERR{tg}CI', f'[{b[1]:+.2f},{b[2]:+.2f}]', '{}')

nc2 = pd.read_csv('centroid_dist_cv_val.csv').drop_duplicates('model').set_index('model')
for n, tg in ((40, 'FORTY'), (80, 'EIGHTY'), (160, 'ONESIXTY')):
    g = CG[(CG.n == n) & CG.dhat0.notna() & (CG.dhat0 > 0)].set_index('model').join(nc2[['cdist_cv', 'NC2_equiangular']], how='inner')
    ld0 = np.log(g.dhat0.values); ld = np.log(g.dhat.values); lcv = np.log(g.cdist_cv.values); lnc = np.log(g.NC2_equiangular.values); yy = np.log(g.err5.values)
    mac(f'SLCV{tg}', float(np.polyfit(lcv, ld0, 1)[0]), '{:+.2f}'); mac(f'RCVZERO{tg}', _r(lcv, ld0))
    mac(f'SLNC{tg}', float(np.polyfit(lnc, ld0, 1)[0]), '{:+.2f}'); mac(f'RNC{tg}', _r(lnc, ld0))
    _c = _rci(lnc, ld0); mac(f'RNC{tg}CI', f'[{_c[1]:+.2f},{_c[2]:+.2f}]', '{}')
    mac(f'SLNCMEAS{tg}', float(np.polyfit(lnc, ld, 1)[0]), '{:+.2f}'); mac(f'RNCMEAS{tg}', _r(lnc, ld))
    mac(f'SLNCRES{tg}', float(np.polyfit(lnc, ld - ld0, 1)[0]), '{:+.2f}'); mac(f'CVSHARE{tg}', float(_r(lcv, ld0) ** 2), '{:.2f}')
    mac(f'NNC{tg}', str(len(g)), '{}')
    mac(f'RNCERR', _r(lnc, yy))
rec('simplex.imagenet', 'Sec 4, Fig 4', 'log residual-free estimate ~ -1.05 log CV; vs NC2 equiangularity r=-0.925, slope -0.95 at n=80',
    'mech/cen_*.csv + centroid_dist_cv_val.csv (cdcv_val.py)', 'OLS slope in logs; Pearson r', 'post hoc', '194 networks')

tn = pd.read_csv('traj_csv/train_nc2.csv')
for n, tg in ((40, 'FORTY'), (80, 'EIGHTY')):
    g = tn[tn.n == n]; sl, rs, re9, rm = [], [], [], []
    for run, gg in g.groupby('run'):
        gg = gg[(gg.dhat0 > 0) & gg.dhat0.notna()]
        if len(gg) < 5: continue
        sl.append(np.polyfit(np.log(gg.nc2_equi), np.log(gg.dhat0), 1)[0]); rs.append(_sp2(gg.nc2_equi, gg.dhat0).statistic)
        re9.append(_sp2(gg.nc2_equi, gg.test_err).statistic); rm.append(_sp2(gg.dhat, gg.dhat0).statistic)
    mac(f'TRNCSLOPE{tg}', float(np.median(sl)), '{:+.2f}')
    mac(f'TRNCSLOPE{tg}IQR', f'[{np.percentile(sl,25):+.2f},{np.percentile(sl,75):+.2f}]', '{}')
    mac(f'TRNCRHO{tg}', float(np.median(rs))); mac(f'TRNCERRRHO', float(np.median(re9)))
    mac(f'TRNCRUNS', str(len(sl)), '{}')
_e0 = tn[tn.n == tn.n.min()].groupby('epoch').nc2_equi.median()
mac('TRNCZERO', float(_e0.loc[0]), '{:.2f}'); mac('TRNCONE', float(_e0.loc[1]), '{:.2f}'); mac('TRNCLAST', float(_e0.iloc[-1]), '{:.2f}')
mac('TRNCLASTEPOCH', str(int(_e0.index[-1])), '{}')
rec('simplex.training', 'Sec 4, Fig 4', 'within-run slope log d0 ~ log NC2 median -0.83; rho(NC2,err)=+0.99',
    'traj_csv/train_nc2.csv (train_nc2.py)', 'within-run OLS slope and Spearman, medians over 20 runs', 'post hoc', '20 runs x 14 checkpoints')

es = pd.read_csv('sweeps/estF_all.csv'); es['y'] = np.log(es.model.map(_E))
EA = es.groupby(['design', 'm', 'model', 'pop', 'k']).agg(ratio=('ratio', 'mean'), mle=('mle', 'mean'), res=('res', 'mean'), cen=('cen', 'mean'), y=('y', 'first')).reset_index()
def _cross(prof):
    prof = sorted(prof)
    for i in range(len(prof) - 1):
        if prof[i][1] > 0 >= prof[i + 1][1]:
            t9 = prof[i][1] / (prof[i][1] - prof[i + 1][1])
            return float(np.exp(np.log(prof[i][0]) + t9 * (np.log(prof[i + 1][0]) - np.log(prof[i][0]))))
    return None
UD = {'four_per_class': 'FOUR', 'K200_m5': 'FIVE', 'strat_K100_m20': 'TWENTY', 'K50_m20': 'KFIFTY'}
for des, g in EA.groupby('design'):
    for sub, sfx in (('all', ''), ('FAM', 'F')):
        gg = g if sub == 'all' else g[g['pop'] == 'FAM']
        pr = [(k, _r(np.log(gk.ratio.values), gk.y.values)) for k, gk in gg.groupby('k')]
        pm = [(k, _r(np.log(gk.mle.values), gk.y.values)) for k, gk in gg.groupby('k') if gk.mle.notna().sum() > 10]
        cr, cm = _cross(pr), _cross(pm)
        mac(f'UNI{sfx}RATIO{UD[des]}', f'{cr:.1f}' if cr else '--', '{}')
        mac(f'UNI{sfx}MLE{UD[des]}', f'{cm:.0f}' if cm else f'$>{int(max(k for k,_ in pm))}$', '{}')
        if cr and cm: mac(f'UNI{sfx}RATE{UD[des]}', cm / cr, '{:.1f}')
        mac(f'UNI{sfx}MLELAST{UD[des]}', pm[-1][1])

_fs = EA[(EA.design == 'strat_K100_m20') & (EA['pop'] == 'FAM')].copy()
_fs['deep'] = _fs.model.str.contains('101|152')
for dp, tg in ((True, 'DEEP'), (False, 'SH')):
    for k, tk in ((15, 'FIFTEEN'), (20, 'TWENTY'), (30, 'THIRTY')):
        gk = _fs[(_fs.deep == dp) & (_fs.k == k)]
        mac(f'FAM{tg}{tk}', _r(np.log(gk.ratio.values), gk.y.values))
for k, tk in ((10, 'TEN'), (15, 'FIFTEEN'), (20, 'TWENTY'), (30, 'THIRTY')):
    gk = _fs[_fs.k == k]; mac(f'FAMSTEP{tk}', _r(np.log(gk.ratio.values), gk.y.values))

_pc = np.log(EA[EA.k == 80].pivot_table(index='model', columns='design', values='cen')).corr().values
_pr = np.log(EA[EA.k == 1].pivot_table(index='model', columns='design', values='res'))
mac('DIVCENLO', float(_pc[np.triu_indices(4, 1)].min()), '{:.2f}'); mac('DIVCENHI', float(_pc[np.triu_indices(4, 1)].max()), '{:.2f}')
mac('DIVRESSAME', float(min(_pr.corr().loc['K50_m20', 'strat_K100_m20'], _pr.corr().loc['K200_m5', 'four_per_class'])), '{:.2f}')
_off = [_pr.corr().loc[a, b] for a in ('K50_m20', 'strat_K100_m20') for b in ('K200_m5', 'four_per_class')]
mac('DIVRESDIFFLO', min(_off), '{:.2f}'); mac('DIVRESDIFFHI', max(_off), '{:.2f}')
rec('universality', 'Sec 5, Fig 4', 'the MLE flips too, at 2-4 m; the centroid-only estimate is design-invariant (r 0.90-0.99)',
    'sweeps/estF_all.csv (estimators_fast.py)', 'crossing of Pearson r profile; cross-design correlation', 'post hoc', '222 networks, four designs')

fd = pd.read_csv('traj_csv/family_decomp.csv')
def _vs(z, z0, y, tag):
    gap = z - z0
    mac(f'VS{tag}ZO', float(np.var(z0)), '{:.3f}'); mac(f'VS{tag}GAP', float(np.var(gap)), '{:.3f}')
    mac(f'VS{tag}RZO', _r(z0, y)); mac(f'VS{tag}RGAP', _r(gap, y)); mac(f'VS{tag}RZ', _r(z, y)); mac(f'VS{tag}N', str(len(z)), '{}')
for src, tag in (('wd', 'WD'), ('interv', 'LS'), ('p10', 'ORD')):
    g = fd[(fd.src == src) & (fd.n == 80) & fd.z0.notna()]
    _vs(g.z.values, g.z0.values, g.y.values, tag)
g = CG[(CG.n == 80) & CG.dhat0.notna() & (CG.dhat0 > 0)]
_vs(np.log(g.dhat.values), np.log(g.dhat0.values), np.log(g.err5.values), 'IMG')
_pm = cen.drop_duplicates('model').set_index('model')['pop']
_vs(*(lambda h: (np.log(h.dhat.values), np.log(h.dhat0.values), np.log(h.err5.values)))(g[g.model.map(_pm) == 'FAM']), 'FAMC')
tc2 = pd.read_csv('traj_csv/train_cen.csv'); h = tc2[(tc2.n == 80) & tc2.dhat0.notna() & (tc2.dhat0 > 0)]
_vs(np.log(h.dhat.values), np.log(h.dhat0.values), np.log(h.test_err.values), 'TR')
rec('variance.split', 'Sec 4, Fig 4', 'in every cohort r(centroid term, err)<0 and r(gap, err)>0; the sign of the measured association follows the term with the larger variance',
    'traj_csv/family_decomp.csv + mech/cen_*.csv + traj_csv/train_cen.csv', 'variance and Pearson r of the two terms of the exact split at n=80', 'post hoc', 'six cohorts')

_one = pur[pur.design == 'one_per_class'].groupby(['model', 'n']).dhat.mean().unstack(); _one.columns = [f'one{c}' for c in _one.columns]
_rs = RG.pivot_table(index='model', columns='n', values='z_res'); _rs.columns = [f'res{c}' for c in _rs.columns]
_cn = CG[CG.n == 80].set_index('model').dhat0.rename('cen80')
_J = _one.join(_rs).join(_cn).dropna(subset=['one1', 'res1', 'res5', 'cen80']); _yj = np.log(_J.index.map(_E).values.astype(float)); _a1 = np.log(_J.one1.values)
mac('MONERESFIVE', _r(_a1, _J.res5.values)); mac('MONERESONE', _r(_a1, _J.res1.values)); mac('MONECEN', _r(_a1, np.log(_J.cen80.values)))
_Xo = np.column_stack([np.ones(len(_J)), _J.res5.values]); _ro = lambda v: v - _Xo @ np.linalg.lstsq(_Xo, v, rcond=None)[0]
mac('MONEERRR', _r(_a1, _yj)); mac('MONEPARTRES', _r(_ro(_a1), _ro(_yj))); mac('MONEN', str(len(_J)), '{}')
rec('readout.onearm', 'Sec 3', 'one-per-class rank-1 estimate tracks the residual-only estimate (+0.86) not the centroid readout (-0.52); partial with error given residual-only -0.04',
    'purity/pur_*.csv + sweeps/res_*.csv + mech/cen_*.csv', 'Pearson r across networks; partial by residualising', 'post hoc (answers a review objection)', f'{len(_J)} networks')

_cvv = nc2.cdist_cv.values
mac('CVLO', float(np.percentile(_cvv, 5)), '{:.2f}'); mac('CVHI', float(np.percentile(_cvv, 95)), '{:.2f}'); mac('CVMED', float(np.median(_cvv)), '{:.2f}')

from scipy.stats import spearmanr as _spz
_zf = [f for f in _g4.glob('traj_csv/zoo/*.csv') if 'smoke' not in f]
if _zf:
    ZZ = pd.concat([pd.read_csv(f) for f in _zf], ignore_index=True); ZZ['y'] = np.log(ZZ.probe_err.clip(1e-3))
    ZG = ZZ.groupby(['dataset', 'model', 'layer', 'nlayers', 'm', 'n']).agg(dhat=('dhat', 'mean'), z_res=('z_res', 'mean'), dhat0=('dhat0', 'mean'), nc2=('nc2', 'mean'), y=('y', 'first')).reset_index()
    def _crossz(prof):
        prof = sorted(prof)
        for i in range(len(prof) - 1):
            a, b = prof[i][1], prof[i + 1][1]
            if a * b < 0: return float(np.exp(np.log(prof[i][0]) + a / (a - b) * (np.log(prof[i + 1][0]) - np.log(prof[i][0]))))
        return None
    mac('LZMODELS', str(ZZ.model.nunique()), '{}'); mac('LZLAYERS', str(int(ZZ.groupby('model').nlayers.first().sum())), '{}')
    DT = {'banking77': 'B', 'clinc150': 'C'}; MT = {1: 'ONE', 2: 'TWO', 5: 'FIVE', 20: 'TWENTY'}
    for ds, dt in DT.items():
        for m, mt in MT.items():
            g = ZG[(ZG.dataset == ds) & (ZG.m == m)]; last = g[g.layer == g.nlayers]
            pl = [(n, _r(np.log(gg.dhat.values), gg.y.values)) for n, gg in last.groupby('n')]
            wm = [(n, float(np.median([_spz(np.log(h.dhat), h.y).statistic for _, h in gg.groupby('model') if len(h) >= 6]))) for n, gg in g.groupby('n')]
            mac(f'LZ{dt}LASTLO{mt}', pl[0][1]); mac(f'LZ{dt}LASTHI{mt}', pl[-1][1]); mac(f'LZ{dt}LASTN{mt}', str(pl[-1][0]), '{}')
            c = _crossz(pl); mac(f'LZ{dt}LASTX{mt}', f'{c/m:.1f}' if c else '--', '{}')
            mac(f'LZ{dt}WITHLO{mt}', wm[0][1]); mac(f'LZ{dt}WITHHI{mt}', wm[-1][1])
            c = _crossz(wm); mac(f'LZ{dt}WITHX{mt}', f'{c/m:.1f}' if c else '--', '{}')
        g = ZG[(ZG.dataset == ds) & (ZG.m == 20)]
        g1 = g[g.n == 1]; l1 = g1[g1.layer == g1.nlayers]
        mac(f'LZ{dt}RESFULL', _r(np.log(g1.dhat.values), g1.z_res.values)); mac(f'LZ{dt}RESFULLLAST', _r(np.log(l1.dhat.values), l1.z_res.values))
        mac(f'LZ{dt}RESFULLWITH', float(np.median([_spz(np.log(h.dhat), h.z_res).statistic for _, h in g1.groupby('model') if len(h) >= 6])))
        mac(f'LZ{dt}RESERRLAST', _r(l1.z_res.values, l1.y.values)); mac(f'LZ{dt}RESERRWITH', float(np.median([_spz(h.z_res, h.y).statistic for _, h in g1.groupby('model') if len(h) >= 6])))
        for n, nt in ((60, 'SIXTY'), (80, 'EIGHTY')):
            gn = g[g.n == n]; ln = gn[gn.layer == gn.nlayers]; ok = np.isfinite(gn.dhat0.values)
            mac(f'LZ{dt}CENFULL{nt}', _r(np.log(gn.dhat.values), np.log(gn.dhat0.values))); mac(f'LZ{dt}CENFULLLAST{nt}', _r(np.log(ln.dhat.values), np.log(ln.dhat0.values)))
            mac(f'LZ{dt}CENERRWITH{nt}', float(np.median([_spz(np.log(h.dhat0), h.y).statistic for _, h in gn.groupby('model') if len(h) >= 6])))
            mac(f'LZ{dt}NCR{nt}', _r(np.log(gn.nc2.values), np.log(gn.dhat0.values))); mac(f'LZ{dt}NCSL{nt}', float(np.polyfit(np.log(gn.nc2.values[ok]), np.log(gn.dhat0.values[ok]), 1)[0]), '{:+.2f}')

    for ds, dt in DT.items():
        g80 = ZG[(ZG.dataset == ds) & (ZG.m == 20) & (ZG.n == 80)]; rows80 = []
        for mdl, gg in g80.groupby('model'):
            gg = gg[np.isfinite(gg.dhat0)]
            if len(gg) < 6: continue
            z = np.log(gg.dhat.values); z0 = np.log(gg.dhat0.values); rows80.append((_r(z0, gg.y.values), _r(z - z0, gg.y.values)))
        rows80 = np.array(rows80); mac(f'LZ{dt}WITHCENERR', float(np.median(rows80[:, 0]))); mac(f'LZ{dt}WITHGAPERR', float(np.median(rows80[:, 1])))
        g60 = ZG[(ZG.dataset == ds) & (ZG.m == 20) & (ZG.n == 60)]
        _cvz = ZZ[(ZZ.dataset == ds) & (ZZ.m == 20)].groupby(['model', 'layer']).cent_cv.mean()
        mac(f'LZ{dt}CVLO', float(_cvz.min()), '{:.2f}'); mac(f'LZ{dt}CVHI', float(_cvz.max()), '{:.2f}')
    rec('language.zoo', 'Sec 5, Fig 5', 'switch and both readouts reproduce on 14 LMs x all layers; sign convention depends on the cohort compared',
        'traj_csv/zoo/*.csv (llm_zoo.py)', 'Pearson across (model,layer) units, last-layer across models, within-model Spearman', 'post hoc', f'{ZZ.model.nunique()} models, {int(ZZ.groupby("model").nlayers.first().sum())} layers')

_grid_rows = []
if _kmf:
    for _d, _v in sorted(_cr.items(), key=lambda kv: (ARM[kv[0]][1], ARM[kv[0]][0])):
        if _d in ('one_per_class', 'two_per_class', 'four_per_class', 'strat_K100_m20', 'K50_m20', 'K200_m5', 'K100_m10', 'K50_m10', 'K25_m20', 'K200_m10'): continue
        _K1, _m1 = ARM[_d]; _grid_rows.append(f"$K{{=}}{_K1}$, $m{{=}}{_m1}$ & {_K1} & {_m1} & {_K1*_m1} & {_v:.2f} & {_v/_m1:.2f}\\\\")
with open('../grid_table.tex', 'w') as f:
    f.write('% GENERATED by manifest_early.py\n\\begin{table}[h]\\centering\\footnotesize\n')
    f.write('\\caption{The two-factor probe grid: ten further arms varying $K$ at fixed $m$ and $m$ at fixed $K$, same networks, three draws each; crossings are the log-interpolated zero of the correlation profile.}\n\\label{tab:grid}\n')
    f.write('\\begin{tabular}{@{}lrrrrr@{}}\\toprule\narm & $K$ & $m$ & $N$ & crossing $n^\\ast$ & $n^\\ast/m$\\\\\\midrule\n')
    f.write(('\n'.join(_grid_rows) if _grid_rows else 'pending & & & & & \\\\') + '\n\\bottomrule\\end{tabular}\\end{table}\n')

from scipy.stats import spearmanr as _sph
HL = pd.read_csv('traj_csv/upgrades/layers_readouts.csv')
HG = HL.groupby(['model', 'design', 'layer_idx', 'layer', 'n']).agg(id=('id', 'mean'), res=('res', 'mean'), cen=('cen', 'mean'), P=('P_n', 'mean')).reset_index()
def _fall(col, design, n):
    T = []
    for mdl, g in HG[(HG.design == design) & (HG.n == n)].groupby('model'):
        g = g.sort_values('layer_idx'); v = g[col].values; v = v[np.isfinite(v)]
        if len(v) >= 3: T.append((v.max() - v[-1]) / v.max())
    T = np.array(T); return float(np.median(T)), int((T > 0.5).sum()), len(T)
for tag, col, des, n in (('PUB', 'id', 'P', 1), ('STRAD', 'id', 'D', 10), ('CROSSTWO', 'id', 'D', 40), ('CROSSFOUR', 'id', 'D', 80), ('RES', 'res', 'D', 3), ('CEN', 'cen', 'D', 40)):
    t, c, nn = _fall(col, des, n); mac(f'HBT{tag}', t, '{:.2f}'); mac(f'HBC{tag}', str(c), '{}')
mac('HBN', str(HG.model.nunique()), '{}')
_d = []; _pk = 0
for mdl, g in HG[(HG.design == 'P') & (HG.n == 1)].groupby('model'):
    g = g.sort_values('layer_idx'); _d += list(zip(np.diff(np.log(g.id.values)), np.diff(g.P.values)))
_d = np.array(_d); mac('HBTRANS', str(len(_d)), '{}'); mac('HBRHO', float(_sph(_d[:, 0], _d[:, 1]).statistic))
_j = _d[:, 1] > 0.2; mac('HBJUMPN', str(int(_j.sum())), '{}'); mac('HBJUMPRATIO', float(np.exp(np.median(_d[_j, 0]))), '{:.2f}')
_j1 = _d[:, 1] > 0.1; mac('HBJUMPNONE', str(int(_j1.sum())), '{}'); mac('HBJUMPRATIOONE', float(np.exp(np.median(_d[_j1, 0]))), '{:.2f}')

_rj = []
for mdl, g in HG[(HG.design == 'D') & (HG.n == 3)].groupby('model'):
    g = g.sort_values('layer_idx'); _rj += list(np.diff(np.log(g.res.values)))
_rj = np.array(_rj); mac('HBRESJUMPRATIO', float(np.exp(np.median(_rj[_j]))) if _j.sum() else np.nan, '{:.2f}')

_pp = HG[(HG.design == 'D') & (HG.n == 1)].copy(); _pp['rel'] = _pp.groupby('model').layer_idx.transform(lambda x: x / x.max())
mac('HBPUREARLY', float(_pp[_pp.rel <= 0.67].P.median()), '{:.2f}'); mac('HBPURPEN', float(_pp[_pp.groupby('model').rel.transform(lambda x: x == sorted(x.unique())[-2])].P.median()), '{:.2f}'); mac('HBPURLAST', float(_pp[_pp.rel == 1].P.median()), '{:.2f}')

_m = 0; _t = 0
for mdl, g in HG[(HG.design == 'D') & (HG.n == 3)].groupby('model'):
    g = g.sort_values('layer_idx'); gp = HG[(HG.design == 'P') & (HG.n == 1) & (HG.model == mdl)].sort_values('layer_idx')
    a = int(np.nanargmax(gp.id.values)); b = int(np.nanargmax(g.res.values)); _t += 1; _m += int(abs(a - b) <= 1)
mac('HBPEAKMATCH', str(_m), '{}'); mac('HBPEAKN', str(_t), '{}')
rec('hunchback', 'Sec 5, Fig 6', 'depth-profile fall T=0.82 at the published window vs 0.29 at 4m; change tracks purity change at -0.83', 'traj_csv/upgrades/layers_readouts.csv (layers_readouts.py, protocol 18 pre-registered 2026-09-13)', 'fractional fall from peak to last hidden layer, medians over networks', 'frozen design, post hoc readouts', '13 networks, 2 draws')

EP = pd.read_csv('traj_csv/upgrades/early_pred.csv'); EF = EP[EP.src.isin(['wd', 'interv'])]
_fin = EF[EF.epoch == 100].set_index('run').test_err
def _knob(r): return r.split('_')[2]
for e, et in ((5, 'FIVE'), (8, 'EIGHT'), (12, 'TWELVE'), (16, 'SIXTEEN')):
    g = EF[EF.epoch == e].set_index('run').join(_fin.rename('final')).dropna(); g['knob'] = [_knob(r) for r in g.index]
    mac(f'LIERR{et}', float(_sph(g.test_err, g.final).statistic)); mac(f'LITIGHT{et}', float(_sph(g.tight, g.final).statistic))
    mac(f'LIMEAS{et}', float(_sph(g.meas80, g.final).statistic)); mac(f'LICEN{et}', float(_sph(g.cen80, g.final).statistic))
    for col, ct in (('test_err', 'ERR'), ('tight', 'TIGHT'), ('meas80', 'MEAS')):
        for k in g.knob.unique():
            tr = g[g.knob != k]; te = g[g.knob == k]; b = np.polyfit(np.log(tr[col]), np.log(tr.final), 1); g.loc[te.index, 'pred'] = np.exp(np.polyval(b, np.log(te[col])))
        mac(f'LILOKO{ct}{et}', float(_sph(g.pred, g.final).statistic))
    X = np.column_stack([np.ones(len(g)), np.log(g.test_err)]); rr = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
    mac(f'LIPART{et}', float(_sph(rr(np.log(g.tight.values)), rr(np.log(g.final.values))).statistic))
    mac(f'LIERRLO{et}', float(g.test_err.min()), '{:.2f}'); mac(f'LIERRHI{et}', float(g.test_err.max()), '{:.2f}')
    if e == 8: mac('LIN', str(len(g)), '{}'); mac('LIKNOBS', str(g.knob.nunique()), '{}')
mac('LIFINLO', float(_fin.min()), '{:.3f}'); mac('LIFINHI', float(_fin.max()), '{:.3f}')
_gp = EP[EP.epoch == 8].set_index('run').join(EP[EP.epoch == 100].set_index('run').test_err.rename('final')).dropna()
mac('LIPOOLTIGHT', float(_sph(_gp.tight, _gp.final).statistic)); mac('LIPOOLN', str(len(_gp)), '{}')
rec('leading', 'Sec 5, Fig 7', 'tightness at epoch 8 orders final error at rho=0.88 in a 41-run regulariser family; error at epoch 8 does not (-0.03)', 'traj_csv/upgrades/early_pred.csv (early_pred.py)', 'Spearman across runs; leave-one-knob-out; partial given error', 'post hoc', '41 runs, 9 settings')

FGm = pd.read_csv('traj_csv/family_geom.csv'); _w = FGm[(FGm.src == 'wd') & (FGm.epoch == FGm.epoch.max())].groupby(['run', 'n']).agg(dhat=('dhat', 'mean'), err=('test_err', 'first')).reset_index()
for n, nt in ((1, 'ONE'), (80, 'EIGHTY')):
    g = _w[_w.n == n]; mac(f'WDR{nt}', _r(np.log(g.dhat.values), np.log(g.err.values)))
mac('WDN', str(_w.run.nunique()), '{}')

_TT = pd.read_csv('grid_crossings.csv').dropna(subset=['nstar']); _TT = _TT[_TT.m >= 2]
_Kv = _TT.K.values.astype(float); _mv = _TT.m.values.astype(float); _rv = _TT.nstar.values / _mv
_Xa = np.column_stack([np.ones(len(_rv)), _Kv - 1]); _ba, *_ = np.linalg.lstsq(_Xa, _rv, rcond=None); _pa = _Xa @ _ba
_resa = _rv - _pa; _sea = np.sqrt((_resa ** 2).sum() / (len(_rv) - 2) * np.linalg.inv(_Xa.T @ _Xa).diagonal())
mac('KAFFB', _ba[0], '{:.2f}'); mac('KAFFBCI', f'[{_ba[0]-1.96*_sea[0]:.2f},{_ba[0]+1.96*_sea[0]:.2f}]', '{}')
mac('KAFFA', _ba[1], '{:.4f}'); mac('KAFFACI', f'[{_ba[1]-1.96*_sea[1]:.4f},{_ba[1]+1.96*_sea[1]:.4f}]', '{}')
mac('KAFFRSQ', 1 - np.var(np.log(_TT.nstar.values) - np.log(_mv * _pa)) / np.var(np.log(_TT.nstar.values)), '{:.3f}')
mac('KAFFN', str(len(_rv)), '{}'); mac('KAFFLOCAL', ', '.join(f'{_ba[1]*k/(1+_ba[1]*k):.2f} at $K={k}$' for k in (50, 200, 1000)), '{}')
rec('crossing.affine', 'Sec 2, App D', f'n*/m = {_ba[0]:.2f} + {_ba[1]:.4f}(K-1), one free slope, R2 {1-np.var(np.log(_TT.nstar.values)-np.log(_mv*_pa))/np.var(np.log(_TT.nstar.values)):.3f}',
    'grid_crossings.csv (grid_analysis.py)', 'least squares of n*/m on K-1 over the arms with m>=2', 'post hoc', f'{len(_rv)} arms')

E2 = pd.read_csv('traj_csv/wd2/early_pred2.csv')
for fam, ft in (('vgg11_c100', 'VGG'), ('resnet18_c10', 'CTEN')):
    g0 = E2[E2.family == fam]; fin = g0[g0.epoch == 100].set_index('run').test_err
    for e, et in ((8, 'EIGHT'), (12, 'TWELVE')):
        g = g0[g0.epoch == e].set_index('run').join(fin.rename('final')).dropna(); g['knob'] = [x.split('_')[2] for x in g.index]
        mac(f'LI{ft}ERR{et}', float(_sph(g.test_err, g.final).statistic)); mac(f'LI{ft}TIGHT{et}', float(_sph(g.tight, g.final).statistic))
        mac(f'LI{ft}MEAS{et}', float(_sph(g.meas4m, g.final).statistic)); mac(f'LI{ft}CEN{et}', float(_sph(g.cen4m, g.final).statistic))
        for col, ct in (('test_err', 'ERR'), ('tight', 'TIGHT'), ('meas4m', 'MEAS')):
            for k in g.knob.unique():
                tr = g[g.knob != k]; te = g[g.knob == k]; b = np.polyfit(np.log(tr[col]), np.log(tr.final), 1); g.loc[te.index, 'pred'] = np.exp(np.polyval(b, np.log(te[col])))
            mac(f'LI{ft}LOKO{ct}{et}', float(_sph(g.pred, g.final).statistic))
        if e == 8: mac(f'LI{ft}N', str(len(g)), '{}'); mac(f'LI{ft}FINLO', float(g.final.min()), '{:.3f}'); mac(f'LI{ft}FINHI', float(g.final.max()), '{:.3f}')
rec('leading.families', 'Sec 5, App D', 'in three regulariser families an early geometric readout orders final error while the error curve does not; which readout leads differs by family',
    'traj_csv/wd2/early_pred2.csv (early_pred2.py) + early_pred.csv', 'Spearman across runs at epochs 8 and 12; leave-one-setting-out', 'post hoc', '41 + 24 + 24 runs')

def _crit(z, z0, y, tag):
    gap = z - z0; rX = _r(z0, y); rY = _r(gap, y); a = float(z0.std() * rX); b = float(gap.std() * rY)
    mac(f'CC{tag}X', a, '{:+.3f}'); mac(f'CC{tag}Y', b, '{:+.3f}'); mac(f'CC{tag}SUM', a + b, '{:+.3f}'); mac(f'CC{tag}XY', _r(z0, gap))
    mac(f'CC{tag}VARRATIO', float(np.var(z0 + gap) / (np.var(z0) + np.var(gap))), '{:.2f}')
_g = CG[(CG.n == 80) & CG.dhat0.notna() & (CG.dhat0 > 0)]
_crit(np.log(_g.dhat.values), np.log(_g.dhat0.values), np.log(_g.err5.values), 'IMG')
_gf = _g[_g.model.map(_pm) == 'FAM']; _crit(np.log(_gf.dhat.values), np.log(_gf.dhat0.values), np.log(_gf.err5.values), 'FAMC')
for src, tag in (('p10', 'ORD'), ('interv', 'LS'), ('wd', 'WD')):
    h = fd[(fd.src == src) & (fd.n == 80) & fd.z0.notna()]; _crit(h.z.values, h.z0.values, h.y.values, tag)
_gn = CG[(CG.n == 80) & CG.dhat0.notna()].set_index('model').join(nc2[['cdist_cv', 'NC2_equiangular', 'NC2_equinorm']], how='inner')
_l0 = np.log(_gn.dhat0.values); _lg = np.log(_gn.cdist_cv.values); _la = np.log(_gn.NC2_equiangular.values); _ln = np.log(_gn.NC2_equinorm.values)
_X3 = np.column_stack([np.ones(len(_gn)), _la, _ln]); _b3, *_ = np.linalg.lstsq(_X3, _lg, rcond=None)
mac('GAMREGA', _b3[1], '{:.2f}'); mac('GAMREGN', _b3[2], '{:.2f}'); mac('GAMREGRSQ', 1 - np.var(_lg - _X3 @ _b3) / np.var(_lg), '{:.3f}')
mac('RGAMNORM', _r(_lg, _ln)); mac('RDZERONORM', _r(_l0, _ln))
_Xa = np.column_stack([np.ones(len(_gn)), _la]); _ra = lambda v: v - _Xa @ np.linalg.lstsq(_Xa, v, rcond=None)[0]
mac('PDZEROGAMGIVENANG', _r(_ra(_l0), _ra(_lg)))
_Xg = np.column_stack([np.ones(len(_gn)), _lg]); _rg = lambda v: v - _Xg @ np.linalg.lstsq(_Xg, v, rcond=None)[0]
mac('PDZEROANGGIVENGAM', _r(_rg(_l0), _rg(_la)))
import os as _os
if _os.path.exists('centroid_query_cv.csv'):
    _q = pd.read_csv('centroid_query_cv.csv').drop_duplicates('model').set_index('model'); _gq = _gn.join(_q[['query_cv']], how='inner')
    mac('RDZEROQCV', _r(np.log(_gq.dhat0.values), np.log(_gq.query_cv.values))); mac('SLDZEROQCV', float(np.polyfit(np.log(_gq.query_cv.values), np.log(_gq.dhat0.values), 1)[0]), '{:+.2f}')
    mac('RQCVANG', _r(np.log(_gq.query_cv.values), np.log(_gq.NC2_equiangular.values))); mac('NQCV', str(len(_gq)), '{}')
    _qr = _gq.query_cv / _gq.NC2_equiangular; mac('QCVNCRATIO', float(_qr.median()), '{:.2f}'); mac('QCVNCRATIOLO', float(_qr.quantile(.25)), '{:.2f}'); mac('QCVNCRATIOHI', float(_qr.quantile(.75)), '{:.2f}')
rec('review.cohortcriterion', 'Sec 4', 'sign of the measured association = sign(sd(X) r_XE + sd(Y) r_YE) in all five cohorts; terms anti-correlated', 'mech/cen_*.csv + traj_csv/family_decomp.csv', 'products of sd and correlation', 'post hoc (answers a review objection)', 'five cohorts')

if _os.path.exists('sweeps/val2/sweep.csv') and _os.path.exists('sweeps/val2/headcheck.csv'):
    from scipy.special import digamma as _dg
    _hc = pd.read_csv('sweeps/val2/headcheck.csv'); _sw = pd.read_csv('sweeps/val2/sweep.csv')
    _hc['gap'] = (_hc.acc1_here - _hc.published_acc1).abs()
    mac('RXN', str(len(_hc)), '{}'); mac('RXHEADMAX', _hc.gap.max(), '{:.1f}'); mac('RXHEADWITHINONE', str(int((_hc.gap <= 1.0).sum())), '{}')
    _sm = _sw.groupby(['model', 'n']).dhat.mean().unstack('n'); _hc = _hc.set_index('model'); _sm = _sm.join(_hc[['published_err5', 'acc1_here']], how='inner')
    _ye = np.log(_sm.published_err5.values); _yo = np.log(100 - _sm.acc1_here.values)
    for _n, _t in ((1, 'ONE'), (5, 'FIVE'), (20, 'TWENTY'), (80, 'EIGHTY')):
        mac(f'RXR{_t}', _r(np.log(_sm[_n].values), _ye)); mac(f'RXROWN{_t}', _r(np.log(_sm[_n].values), _yo))
    _od = pd.read_csv('origdesign_222.csv').drop_duplicates(['model', 'n']).set_index(['model', 'n']).L_eval.unstack('n')
    _j = _sm.join(_od.rename(columns={1: 'L1', 80: 'L80'}), how='inner')
    mac('RXAGREEONE', _r(np.log(_j[1].values), np.log((_dg(2) - _dg(1)) / _j.L1.values))); mac('RXAGREEEIGHTY', _r(np.log(_j[80].values), np.log((_dg(160) - _dg(80)) / _j.L80.values)))
    mac('RXNAGREE', str(len(_j)), '{}')
    rec('review.reextraction', 'Sec 5, App B', f"n=1 r={_r(np.log(_sm[1].values), _ye):+.3f}; n=80 r={_r(np.log(_sm[80].values), _ye):+.3f}", 'sweeps/val2/{headcheck,sweep}.csv', 'Pearson r, log dhat vs log published err5; 10k-image subset, 5 draws of 2000', 'post hoc (independent pipeline)', f'{len(_hc)} torchvision networks')

import glob as _glob
_MX = pd.concat([pd.read_csv(f) for f in _glob.glob('sweeps/mixtures/mix_*.csv')], ignore_index=True)
_Z = _MX.copy()
for _g in 'ISO': _Z[f'L_{_g}'] = _Z[f'L_{_g}'].fillna(0)
_dev = float((_Z.L - (_Z.P_I*_Z.L_I + _Z.P_S*_Z.L_S + _Z.P_O*_Z.L_O)).abs().max()); _ex = int(np.floor(np.log10(_dev)))
mac('MIXMAXDEV', f'{_dev / 10**_ex:.0f}\\times10^{{{_ex}}}', '{}')
mac('MIXROWS', str(len(_MX)), '{}'); mac('MIXNETS', str(_MX.model.nunique()), '{}')
_MA = _MX.groupby(['model', 'pop', 'design', 'K', 'm', 'n']).mean(numeric_only=True).reset_index()
_MA['y'] = np.log(_MA.model.map(err.set_index('model').err5 if 'err5' in err else err)); _MA['tight'] = _MA.model.map(_tt)
mac('MIXNTRAIN', str(_MA[_MA['pop'] == 'main'].model.nunique()), '{}'); mac('MIXNTEST', str(_MA[_MA['pop'] != 'main'].model.nunique()), '{}')
def _rr(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); ok = np.isfinite(a) & np.isfinite(b); return float(np.corrcoef(a[ok], b[ok])[0, 1]) if ok.sum() > 5 else np.nan
_g = _MA[_MA.design == 'strat_K100_m20']
_rres = []; _rat = []
for _n, _h in _g.groupby('n'):
    if _h.L_res.notna().any(): _rres.append(_rr(_h.L_I, _h.L_res)); _rat.append(float(np.nanmedian(_h.L_I / _h.L_res)))
mac('MIXRRESLO', min(_rres)); mac('MIXRRESHI', max(_rres)); mac('MIXRATRESLO', min(_rat), '{:.2f}'); mac('MIXRATRESHI', max(_rat), '{:.2f}')
for _n, _t in ((20, 'M'), (40, 'TWOM'), (80, 'FOURM')):
    _h = _g[_g.n == _n]
    mac(f'MIXRCEN{_t}', _rr(np.log(_h.L_O), np.log(_h.L_cen))); mac(f'MIXRATCEN{_t}', float(np.nanmedian(_h.L_O / _h.L_cen)), '{:.2f}')
    mac(f'MIXBLURR{_t}', _rr(np.log(_h.L_O / _h.L_cen), np.log(_h.tight)))
    _ok = np.isfinite(np.log(_h.L_O / _h.L_cen)) & np.isfinite(np.log(_h.tight))
    mac(f'MIXBLURSL{_t}', float(np.polyfit(np.log(_h.tight[_ok]), np.log((_h.L_O / _h.L_cen)[_ok]), 1)[0]), '{:+.2f}')
for _n, _t in ((1, 'ONE'), (5, 'FIVE'), (10, 'TEN'), (15, 'FIFTEEN'), (20, 'TWENTY')):
    _h = _g[_g.n == _n]; mac(f'MIXPI{_t}', float(_h.P_I.mean()), '{:.2f}'); mac(f'MIXPS{_t}', float(_h.P_S.mean()), '{:.2f}'); mac(f'MIXPO{_t}', float(_h.P_O.mean()), '{:.2f}')
def _pred(hh, blur=None):
    LI = hh.L_res.where(hh.L_res.notna(), hh.L_I); LO = hh.L_cen.copy()
    if blur is not None: LO = LO * np.exp(blur[0] + blur[1] * np.log(hh.tight))
    LO = LO.where(LO.notna(), hh.L_O); return hh.P_I * LI.fillna(0) + hh.P_S * hh.L_S.fillna(0) + hh.P_O * LO.fillna(0)
_mixtab = []; _DESN = {'strat_K100_m20': ('$K=100$, $m=20$', 'A'), 'K200_m5': ('$K=200$, $m=5$', 'B'), 'K50_m20': ('$K=50$, $m=20$', 'C'), 'four_per_class': ('$K=250$, $m=4$', 'D')}
_KEY = {'strat_K100_m20': {1: 'ONE', 5: 'FIVE', 10: 'TEN', 20: 'TWENTY', 30: 'THIRTY', 40: 'FORTY', 80: 'EIGHTY'}, 'K200_m5': {3: 'THREE', 5: 'FIVE', 10: 'TEN', 80: 'EIGHTY'}, 'K50_m20': {20: 'TWENTY', 40: 'FORTY'}, 'four_per_class': {4: 'FOUR', 10: 'TEN'}}
_PFX = {'strat_K100_m20': 'MIXA', 'K200_m5': 'MIXB', 'K50_m20': 'MIXC', 'four_per_class': 'MIXD'}
_below_dev = []
for _des in _DESN:
    _gd = _MA[_MA.design == _des]
    for _n, _h in _gd.groupby('n'):
        _m = int(_h.m.iloc[0]); _tr = _h[_h['pop'] == 'main']; _te = _h[_h['pop'] != 'main']
        _rm = -_rr(np.log(_te.L), _te.y); _r0 = -_rr(np.log(_pred(_te)), _te.y); _r1 = np.nan; _lv = _rr(np.log(_pred(_te)), np.log(_te.L))
        if _n >= _m and _tr.L_cen.notna().sum() > 10:
            _ok = np.isfinite(np.log(_tr.L_O / _tr.L_cen)) & np.isfinite(np.log(_tr.tight)); _b = np.polyfit(np.log(_tr.tight[_ok]), np.log((_tr.L_O / _tr.L_cen)[_ok]), 1)
            _p1 = _pred(_te, (_b[1], _b[0])); _r1 = -_rr(np.log(_p1), _te.y); _lv = _rr(np.log(_p1), np.log(_te.L))
        else: _below_dev.append(abs(_rm - _r0))
        _meas_mass = float((_te.P_S + _te.P_I * _te.L_res.isna() + _te.P_O * _te.L_cen.isna()).mean())
        _mixtab.append((_DESN[_des][0], _n, _m, _rm, _r0, _r1, _lv, _meas_mass))
        if _des == 'strat_K100_m20' and _n in _KEY[_des]: mac('MIXMEASMASS' + _KEY[_des][_n], _meas_mass, '{:.2f}')
        if _n in _KEY[_des]:
            _k = _PFX[_des] + _KEY[_des][_n]; mac(_k + 'MEAS', _rm); mac(_k + 'NB', _r0)
            if np.isfinite(_r1): mac(_k + 'PRED', _r1)
            mac(_k + 'LEVEL', _lv)
mac('MIXBELOWDEV', max(_below_dev), '{:.2f}')
with open('../mix_table.tex', 'w') as _f:
    _f.write('\\begin{tabular}{@{}llrrrrr@{}}\n\\toprule\ndesign & $n$ & measured & substituted, no blur & substituted, blur fitted on main & $r(\\log\\hat L,\\log L)$ & measured share\\\\\n\\midrule\n')
    _last = None
    for _d, _n, _m, _rm, _r0, _r1, _lv, _mm in _mixtab:
        _dl = _d if _d != _last else ''; _last = _d; _ns = f'${_n}$' + (' $=m$' if _n == _m else '')
        _f.write(f"{_dl} & {_ns} & ${_rm:+.2f}$ & ${_r0:+.2f}$ & {'$'+format(_r1,'+.2f')+'$' if np.isfinite(_r1) else '--'} & ${_lv:.3f}$ & ${_mm:.2f}$\\\\\n")
    _f.write('\\bottomrule\n\\end{tabular}\n')
rec('mixture', 'Sec 3, App A, App D', f"identity exact (max dev {float((_Z.L - (_Z.P_I*_Z.L_I + _Z.P_S*_Z.L_S + _Z.P_O*_Z.L_O)).abs().max()):.0e}); held-out predicted profile", 'sweeps/mixtures/mix_*.csv', 'occupancy-weighted mixture of the two readouts; blur fitted on main zoo, tested on NP+FAM', 'post hoc (held-out test)', f'{_MX.model.nunique()} networks, 4 designs')

_U = pd.concat([pd.read_csv(f) for f in _glob.glob('sweeps/mixtures/unsup_*.csv')], ignore_index=True)
_UA = _U.groupby(['model', 'pop', 'n']).mean(numeric_only=True).reset_index(); _UA['y'] = np.log(_UA.model.map(err.set_index('model').err5 if 'err5' in err else err))
mac('KMNETS', str(_UA.model.nunique()), '{}'); mac('KMARI', float(_UA.ari.median()), '{:.2f}'); mac('KMARIQLO', float(_UA.ari.quantile(.25)), '{:.2f}'); mac('KMARIQHI', float(_UA.ari.quantile(.75)), '{:.2f}')
mac('KMSIZEMED', float(_UA.km_size_med.median()), '{:.1f}'); mac('KMSIZESD', float(_UA.km_size_sd.median()), '{:.1f}')
_lg = lambda h, c: np.log(h[c].where(h[c] > 0))
_rk = []; _rl = []
for _n in (1, 2, 3, 5, 7):
    _h = _UA[_UA.n == _n]; _rk.append(_rr(_lg(_h, 'dhat'), _lg(_h, 'res_km'))); _rl.append(_rr(_lg(_h, 'dhat'), _lg(_h, 'res_lab')))
mac('KMRRESKMLO', min(_rk)); mac('KMRRESKMHI', max(_rk)); mac('KMRRESLABLO', min(_rl)); mac('KMRRESLABHI', max(_rl))
for _n, _t in ((3, 'THREE'), (5, 'FIVE'), (7, 'SEVEN')):
    _h = _UA[_UA.n == _n]; mac(f'KMRESKMERR{_t}', _rr(_lg(_h, 'res_km'), _h.y)); mac(f'KMRESLABERR{_t}', _rr(_lg(_h, 'res_lab'), _h.y)); mac(f'KMRESAGREE{_t}', _rr(_lg(_h, 'res_lab'), _lg(_h, 'res_km'))); mac(f'KMMEASERR{_t}', _rr(_lg(_h, 'dhat'), _h.y))
for _n, _t in ((20, 'TWENTY'), (30, 'THIRTY'), (40, 'FORTY'), (80, 'EIGHTY')):
    _h = _UA[_UA.n == _n]; mac(f'KMRCENKM{_t}', _rr(_lg(_h, 'dhat'), _lg(_h, 'cen_km'))); mac(f'KMRCENLAB{_t}', _rr(_lg(_h, 'dhat'), _lg(_h, 'cen_lab')))
    mac(f'KMCENKMERR{_t}', _rr(_lg(_h, 'cen_km'), _h.y)); mac(f'KMCENLABERR{_t}', _rr(_lg(_h, 'cen_lab'), _h.y)); mac(f'KMCENAGREE{_t}', _rr(_lg(_h, 'cen_lab'), _lg(_h, 'cen_km')))
rec('labelfree', 'Sec 5, App D', 'k-means residual readout reproduces the estimate below m at least as well as the classes; centroid readout degrades past 2m', 'sweeps/mixtures/unsup_*.csv', 'Pearson r across networks, two draws averaged', 'post hoc', f'{_UA.model.nunique()} networks')

_H = pd.concat([pd.read_csv(f) for f in _glob.glob('sweeps/mixtures/hier_*.csv')], ignore_index=True)
_HA = _H.groupby(['model', 'pop', 'design', 'n']).mean(numeric_only=True).reset_index(); _HA['y'] = np.log(_HA.model.map(err.set_index('model').err5 if 'err5' in err else err))
mac('HINETS', str(_HA.model.nunique()), '{}'); mac('HIS', str(int(_H.S.iloc[0])), '{}'); mac('HIC', str(int(_H.c.iloc[0])), '{}'); mac('HIM', str(int(_H.m.iloc[0])), '{}')
for _des, _dt in (('H', 'H'), ('R', 'R')):
    _gd = _HA[_HA.design == _des]
    for _n, _t in ((10, 'M'), (20, 'TWOM'), (80, 'EIGHTM')):
        _h = _gd[_gd.n == _n]; mac(f'HIPSUP{_dt}{_t}', float(_h.P_sup.mean()), '{:.2f}')
    for _n, _t in ((10, 'M'), (15, 'ONEFIVEM'), (20, 'TWOM')):
        _h = _gd[_gd.n == _n]; mac(f'HIRRESSUP{_dt}{_t}', _rr(_lg(_h, 'dhat'), _lg(_h, 'res_sup')))
    _h = _gd[_gd.n == 80]; mac(f'HIRCENSUP{_dt}EIGHTM', _rr(_lg(_h, 'dhat'), _lg(_h, 'cen_sup')))
    _h = _gd[_gd.n == 1]; mac(f'HIERR{_dt}ONE', _rr(_lg(_h, 'dhat'), _h.y))
    _prof = np.array(sorted((int(_n), _rr(_lg(_h, 'dhat'), _h.y)) for _n, _h in _gd.groupby('n')))
    mac(f'HIPLATEAU{_dt}', float(np.nanmin(_prof[:, 1])))
    _i = np.where((_prof[:-1, 1] > 0) & (_prof[1:, 1] <= 0))[0][0]; _x0, _x1, _y0, _y1 = np.log(_prof[_i, 0]), np.log(_prof[_i + 1, 0]), _prof[_i, 1], _prof[_i + 1, 1]
    mac(f'HICROSS{_dt}', float(np.exp(_x0 + (_x1 - _x0) * _y0 / (_y0 - _y1))), '{:.0f}')
rec('hierarchy', 'App D', 'between m and cm the estimate reads residuals about superclass means; no second sign change', 'sweeps/mixtures/hier_*.csv', 'Pearson r across networks', 'post hoc', f'{_HA.model.nunique()} networks')

_IT = pd.concat([pd.read_csv(f) for f in _glob.glob('sweeps/identity/intr3_*.csv')], ignore_index=True)
_IA = _IT.groupby(['model', 'pop', 'design', 'K', 'm', 'n']).mean(numeric_only=True).reset_index(); _IA['y'] = np.log(_IA.model.map(err.set_index('model').err5 if 'err5' in err else err))
mac('INTRNETS', str(_IA.model.nunique()), '{}')
def _xing(prof):
    prof = np.array(prof)
    for _i in range(len(prof) - 1):
        _y0, _y1 = prof[_i, 1], prof[_i + 1, 1]
        if _y0 > 0 and _y1 <= 0:
            _x0, _x1 = np.log(prof[_i, 0]), np.log(prof[_i + 1, 0]); return float(np.exp(_x0 + (_x1 - _x0) * _y0 / (_y0 - _y1)))
    return None
_IPFX = {'four_per_class': 'A', 'K200_m5': 'B', 'K50_m20': 'C', 'strat_K100_m20': 'D'}
for _des, _t in _IPFX.items():
    _g = _IA[_IA.design == _des]
    for _col, _c in (('L', 'MEAS'), ('L_meanB', 'MEAN'), ('L_shuf', 'SHUF'), ('L_sep', 'SEP')):
        _x = _xing([(int(_n), -_rr(np.log(_h[_col].where(_h[_col] > 0)), _h.y)) for _n, _h in _g.groupby('n')])
        mac(f'INTR{_t}{_c}', f'{_x:.1f}' if _x else 'none', '{}')
    mac(f'INTR{_t}RSHUF', min(_rr(np.log(_h.L), np.log(_h.L_shuf.where(_h.L_shuf > 0))) for _n, _h in _g.groupby('n')), '{:.2f}')
    mac(f'INTR{_t}RMEAN', min(_rr(np.log(_h.L), np.log(_h.L_meanB.where(_h.L_meanB > 0))) for _n, _h in _g.groupby('n')), '{:.2f}')
_g = _IA[_IA.design == 'strat_K100_m20']; _h = _g[_g.n == 10]
mac('INTRFRACERR', _rr(_h.I_n / 10, _h.y)); mac('INTRFRACEST', _rr(_h.I_n / 10, -np.log(_h.L)))
_TT = pd.read_csv('sweeps/identity/intruder_train4.csv'); _rows = []
for (_ds, _run), _g in _TT.groupby(['dataset', 'run']):
    _g0 = _g[_g.epoch == 48].set_index('n'); _g1 = _g[_g.epoch == 100].set_index('n')
    for _n in _g0.index:
        _d = {'run': _run, 'n': _n}
        for _col in ('L', 'L_shuf', 'L_meanB', 'L_sep'): _d[_col] = np.log(_g0.loc[_n, _col]) - np.log(_g1.loc[_n, _col])
        _rows.append(_d)
_DD = pd.DataFrame(_rows); mac('INTRTRRUNS', str(_DD.run.nunique()), '{}')
for _col, _c in (('L_shuf', 'SHUF'), ('L_meanB', 'MEAN'), ('L_sep', 'SEP')):
    _ok = np.isfinite(_DD.L) & np.isfinite(_DD[_col]); mac(f'INTRTR{_c}R', _rr(_DD.L[_ok], _DD[_col][_ok]))
    _big = _ok & (_DD.L.abs() > 0.05); mac(f'INTRTR{_c}SIGN', float((np.sign(_DD.L[_big]) == np.sign(_DD[_col][_big])).mean()), '{:.2f}')
    _w1 = 0; _ranks = sorted(_DD.n.unique())
    for _run, _g in _DD.groupby('run'):
        _g = _g.sort_values('n'); _tm = _g.n.values[np.nanargmin(_g.L.values)]; _tp = _g.n.values[np.nanargmin(_g[_col].values)]
        _w1 += abs(_ranks.index(_tm) - _ranks.index(_tp)) <= 1
    mac(f'INTRTR{_c}TROUGH', str(_w1), '{}')
rec('intruders', 'App D', 'crossing placed by the mean intruder curve; training compression reproduced by the per-rank intruder distribution', 'sweeps/identity/intr3_*.csv, intruder_train4.csv', 'order-statistic identity with coarse-grained intruder counts; nothing fitted', 'post hoc', f'{_IA.model.nunique()} networks; {_DD.run.nunique()} training runs')

_MA['ltau'] = np.log(_MA.model.map(_tt).astype(float).values)
def _full(hh, LSp, blur=None):
    LI = hh.L_res.where(hh.L_res.notna(), hh.L_I); LO = hh.L_cen.copy()
    if blur is not None: LO = LO * np.exp(blur[0] + blur[1] * hh.ltau)
    LO = LO.where(LO.notna(), hh.L_O); share = float((hh.P_I * hh.L_res.isna() + hh.P_O * hh.L_cen.isna()).mean())
    return hh.P_I * LI.fillna(0) + hh.P_S * LSp.fillna(0) + hh.P_O * LO.fillna(0), share
_strtab = []; _SKEY = {'strat_K100_m20': {7: 'SEVEN', 10: 'TEN', 15: 'FIFTEEN', 20: 'TWENTY'}, 'K200_m5': {2: 'TWO', 3: 'THREE', 4: 'FOUR', 5: 'FIVE'}, 'K50_m20': {10: 'TEN', 15: 'FIFTEEN'}, 'four_per_class': {2: 'TWO', 3: 'THREE'}}
_SPFX = {'strat_K100_m20': 'STRA', 'K200_m5': 'STRB', 'K50_m20': 'STRC', 'four_per_class': 'STRD'}
for _des in _DESN:
    _gd = _MA[_MA.design == _des]
    for _n, _h in _gd.groupby('n'):
        _m = int(_h.m.iloc[0]); _tr = _h[_h['pop'] == 'main']; _te = _h[_h['pop'] != 'main']
        _ok = np.isfinite(np.log(_tr.L_S)) & np.isfinite(_tr.ltau)
        if _ok.sum() < 20 or _h.P_S.mean() < 0.05: continue
        _b = np.polyfit(_tr.ltau[_ok], np.log(_tr.L_S[_ok]), 1); _LSp = np.exp(_b[1] + _b[0] * _te.ltau)
        _rho = _rr(np.log(_LSp), np.log(_te.L_S)); _p0, _sh = _full(_te, _LSp); _c0 = -_rr(np.log(_p0), _te.y); _cm = -_rr(np.log(_te.L), _te.y); _lv = _rr(np.log(_p0), np.log(_te.L))
        _strtab.append((_DESN[_des][0], _n, _m, float(_h.P_S.mean()), float(_b[0]), _rho, _cm, _c0, _lv, _sh))
        if _n in _SKEY[_des]:
            _k = _SPFX[_des] + _SKEY[_des][_n]; mac(_k + 'R', _rho); mac(_k + 'SL', float(_b[0]), '{:+.2f}'); mac(_k + 'MEAS', _cm); mac(_k + 'PRED', _c0); mac(_k + 'SHARE', _sh, '{:.2f}'); mac(_k + 'PS', float(_h.P_S.mean()), '{:.2f}')
with open('../straddle_table.tex', 'w') as _f:
    _f.write('\\begin{tabular}{@{}llrrrrrrr@{}}\n\\toprule\ndesign & $n$ & $P_S$ & slope on $\\log\\tau$ & held-out $r$ & measured & mixture & $r(\\log\\hat L,\\log L)$ & measured share\\\\\n\\midrule\n')
    _last = None
    for _d, _n, _m, _ps, _sl, _rho, _cm, _c0, _lv, _sh in _strtab:
        _dl = _d if _d != _last else ''; _last = _d; _ns = f'${_n}$' + (' $=m$' if _n == _m else '')
        _f.write(f"{_dl} & {_ns} & ${_ps:.2f}$ & ${_sl:+.2f}$ & ${_rho:+.2f}$ & ${_cm:+.2f}$ & ${_c0:+.2f}$ & ${_lv:.3f}$ & ${_sh:.2f}$\\\\\n")
    _f.write('\\bottomrule\n\\end{tabular}\n')
rec('straddle', 'Sec 3, App D', 'straddling gap predicted from the within-class spread ratio (Theorem 1(ii) form), fitted on main, held out on NP+FAM', 'sweeps/mixtures/mix_*.csv + mech/cen_*.csv', 'log L_S = a_n + c_n log tau; two coefficients per rank', 'post hoc (held-out test)', f'{_MA.model.nunique()} networks, 4 designs')

from scipy.special import digamma as _dgm
_od = pd.read_csv('origdesign_222.csv').drop_duplicates(['model', 'n']); _dp = _od.pivot(index='model', columns='n', values='L_eval')
_dp['err'] = _dp.index.map(err.set_index('model').err5 if 'err5' in err else err); _dp = _dp.dropna()
_dp['d1'] = (_dgm(2) - _dgm(1)) / _dp[1]; _dp['d80'] = (_dgm(160) - _dgm(80)) / _dp[80]
def _rng_block(sel, tag):
    _s = _dp[sel]; _ys = np.log(_s.err.values); mac(f'RANGE{tag}N', str(len(_s)), '{}'); mac(f'RANGE{tag}ONE', _rr(np.log(_s.d1.values), _ys)); mac(f'RANGE{tag}EIGHTY', _rr(np.log(_s.d80.values), _ys))
    _rs = np.random.default_rng(7); _obs = _rr(np.log(_s.d80.values), _ys); _null = np.array([_rr(np.log(_s.d80.values), _rs.permutation(_ys)) for _ in range(5000)]); _pv = float((_null <= _obs).mean()); mac(f'RANGE{tag}P', '<0.001' if _pv < 0.001 else f'{_pv:.3f}', '{}')
_rng_block(_dp.err < 10, 'MODERN'); _rng_block((_dp.err > _dp.err.quantile(.25)) & (_dp.err < _dp.err.quantile(.75)), 'IQR'); _rng_block(_dp.err < _dp.err.median(), 'LOWHALF'); _rng_block(_dp.err > _dp.err.median(), 'HIGHHALF')
mac('RANGEALLONE', _rr(np.log(_dp.d1.values), np.log(_dp.err.values))); mac('RANGEALLEIGHTY', _rr(np.log(_dp.d80.values), np.log(_dp.err.values))); mac('RANGEALLN', str(len(_dp)), '{}')
rec('errorrange', 'Sec 2', 'reversal inside accuracy-restricted cohorts of the pooled 222 (published design)', 'origdesign_222.csv + err5_all.csv', 'Pearson r at n=1 and n=80; permutation p on the n=80 branch', 'post hoc', 'pooled cohort, four restrictions')

_strtab2 = []
for _des in _DESN:
    _gd = _MA[_MA.design == _des]
    for _n, _h in _gd.groupby('n'):
        _m = int(_h.m.iloc[0]); _tr = _h[_h['pop'] == 'main']; _te = _h[_h['pop'] != 'main']
        _ok = np.isfinite(_tr.L_S) & np.isfinite(_tr.ltau)
        if _ok.sum() < 20 or _h.P_S.mean() < 0.05: continue
        _b = np.polyfit(_tr.ltau[_ok], _tr.L_S[_ok], 1); _LSp = pd.Series(_b[1] + _b[0] * _te.ltau.values, index=_te.index)
        _rho = _rr(_LSp, _te.L_S); _p0, _sh = _full(_te, _LSp); _c0 = -_rr(np.log(_p0), _te.y); _cm = -_rr(np.log(_te.L), _te.y); _lv = _rr(np.log(_p0), np.log(_te.L))
        _strtab2.append((_DESN[_des][0], _n, _m, float(_h.P_S.mean()), float(_b[0]), _rho, _cm, _c0, _lv, _sh))
        if _n in _SKEY[_des]:
            _k = 'ADD' + _SPFX[_des][3:] + _SKEY[_des][_n]; mac(_k + 'R', _rho); mac(_k + 'SL', float(_b[0]), '{:+.2f}'); mac(_k + 'MEAS', _cm); mac(_k + 'PRED', _c0); mac(_k + 'SHARE', _sh, '{:.2f}')
with open('../straddle_table.tex', 'w') as _f:
    _f.write('\\begin{tabular}{@{}llrrrrrrr@{}}\n\\toprule\ndesign & $n$ & $P_S$ & slope on $\\log\\tau$ & held-out $r$ & measured & mixture & $r(\\log\\hat L,\\log L)$ & measured share\\\\\n\\midrule\n')
    _last = None
    for _d, _n, _m, _ps, _sl, _rho, _cm, _c0, _lv, _sh in _strtab2:
        _dl = _d if _d != _last else ''; _last = _d; _ns = f'${_n}$' + (' $=m$' if _n == _m else '')
        _f.write(f"{_dl} & {_ns} & ${_ps:.2f}$ & ${_sl:+.2f}$ & ${_rho:+.2f}$ & ${_cm:+.2f}$ & ${_c0:+.2f}$ & ${_lv:.3f}$ & ${_sh:.2f}$\\\\\n")
    _f.write('\\bottomrule\n\\end{tabular}\n')

_tp, _tr4, _tres, _tcen = (float(OUT[k]) for k in ('HBTPUB', 'HBTCROSSFOUR', 'HBTRES', 'HBTCEN'))
mac('HBSHARERES', 100 * (1 - _tres / _tp), '{:.0f}'); mac('HBSHARECEN', 100 * (1 - _tcen / _tp), '{:.0f}'); mac('HBSHARECROSS', 100 * (1 - _tr4 / _tp), '{:.0f}')

from scipy.stats import spearmanr as _spr
_LD = pd.concat([pd.read_csv(f) for f in _glob.glob('traj_csv/depth/*.csv')], ignore_index=True); _LD['model'] = _LD.model.str.split('/').str[-1]
def _rl(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0); return float(np.corrcoef(np.log(a[ok]), np.log(b[ok]))[0, 1]) if ok.sum() > 4 else np.nan
_ldrows = []
for (_mdl, _n), _g in _LD.groupby(['model', 'n']):
    _g = _g.sort_values('rel_depth'); _ldrows.append(dict(model=_mdl, n=_n, r_res=_rl(_g.dhat, _g.res_km), r_cenfix=_rl(_g.dhat, _g.cen_fix), r_resfix=_rl(_g.dhat, _g.res_fix), P=float(_g.P_km.mean()), peak=float(_g.rel_depth.values[np.nanargmax(_g.dhat.values)])))
_LR = pd.DataFrame(_ldrows); mac('LDNETS', str(_LR.model.nunique()), '{}'); mac('LDLAYERS', str(int(_LD.groupby('model').layer.nunique().sum())), '{}')
for _n, _t in ((1, 'ONE'), (3, 'THREE'), (5, 'FIVE'), (10, 'TEN')):
    _h = _LR[_LR.n == _n]; mac(f'LDRRES{_t}', float(_h.r_res.median())); mac(f'LDRRES{_t}LO', float(_h.r_res.quantile(.25))); mac(f'LDPKM{_t}', float(_h.P.median()), '{:.2f}')
for _n, _t in ((20, 'TWENTY'), (40, 'FORTY')):
    _h = _LR[_LR.n == _n]; mac(f'LDRCENFIX{_t}', float(_h.r_cenfix.median())); mac(f'LDRRESFIX{_t}', float(_h.r_resfix.median()))
_shn = []
for _mdl, _g in _LD.groupby('model'):
    _p1 = _g[_g.n == 1].sort_values('layer').dhat.values; _p5 = _g[_g.n == 5].sort_values('layer').dhat.values; _p20 = _g[_g.n == 20].sort_values('layer').dhat.values
    _shn.append((_rl(_p1, _p5), _rl(_p1, _p20)))
_shn = np.array(_shn); mac('LDNULLFIVE', float(np.nanmedian(_shn[:, 0]))); mac('LDNULLTWENTY', float(np.nanmedian(_shn[:, 1])))
mac('LDPEAKONE', float(_LR[_LR.n == 1].peak.median()), '{:.2f}'); mac('LDMIDPEAKONE', str(int(((_LR[_LR.n == 1].peak > 0.2) & (_LR[_LR.n == 1].peak < 0.8)).sum())), '{}')
rec('llmdepth', 'Sec 5, App D', 'unlabelled LLM layer profiles: the within-cluster residual estimate of a k-means partition reproduces the n=1 profile across depth', 'traj_csv/depth/*.csv', 'Pearson r in logs across layers within a model, median over models', 'post hoc', f'{_LR.model.nunique()} language models on WikiText windows')

if _glob.glob('sweeps/gap_statistic/gapstat_*.csv'):
    _GS = pd.concat([pd.read_csv(f) for f in _glob.glob('sweeps/gap_statistic/gapstat_*.csv')], ignore_index=True)
    _GA = _GS.groupby(['model', 'pop', 'n']).mean(numeric_only=True).reset_index()
    _GA = _GA[_GA.model.isin(nc2.index)] if 'nc2' in globals() else _GA
    mac('GAPNETS', str(_GA.model.nunique()), '{}')
    _cgj = CG[CG.dhat0.notna()][['model', 'n', 'dhat0']].rename(columns={'dhat0': 'dhat0_cg'})
    for _n, _t in ((40, 'FORTY'), (80, 'EIGHTY'), (160, 'ONESIXTY')):
        _h = _GA[(_GA.n == _n) & (_GA.G > 0) & (_GA.dhat0 > 0)]; _l0 = np.log(_h.dhat0.values); _lG = np.log(_h.G.values); _lg = np.log(_h.gbar.values); _lq = np.log(_h.Dq.values)
        mac(f'GAPR{_t}', _r(_l0, _lG)); mac(f'GAPSL{_t}', float(np.polyfit(_lG, _l0, 1)[0]), '{:+.2f}')
        mac(f'GAPRGBAR{_t}', _r(_l0, _lg)); mac(f'GAPRDQ{_t}', _r(_l0, _lq)); mac(f'GAPRGQ{_t}', _r(_lg, _lq))
        _vg, _vq, _cv = float(np.var(_lg)), float(np.var(_lq)), float(np.cov(_lg, _lq)[0, 1]); _vt = _vg + _vq + 2 * _cv
        mac(f'GAPVARG{_t}', _vg / _vt, '{:.2f}'); mac(f'GAPVARQ{_t}', _vq / _vt, '{:.2f}'); mac(f'GAPVARCOV{_t}', 2 * _cv / _vt, '{:+.2f}')
        mac(f'GAPIMPLSL{_t}', -(1 + _cv / _vg), '{:+.2f}'); mac(f'GAPSLGBAR{_t}', float(np.polyfit(_lg, _l0, 1)[0]), '{:+.2f}')
        _hh = _h.merge(_cgj[_cgj.n == _n], on='model', how='inner')
        if len(_hh) > 10: mac(f'GAPCONSIST{_t}', _r(np.log(_hh.dhat0.values), np.log(_hh.dhat0_cg.values)))
        _nc = _h.set_index('model').join(nc2[['NC2_equiangular']], how='inner') if 'nc2' in globals() else None
        if _nc is not None and len(_nc) > 10: mac(f'GAPRNCG{_t}', _r(np.log(_nc.G.values), np.log(_nc.NC2_equiangular.values))); mac(f'GAPRNCQ{_t}', _r(np.log(_nc.Dq.values), np.log(_nc.NC2_equiangular.values)))
    rec('gapstat', 'Sec 4, App D', 'first-order statistic G_n of Theorem 2 on the paper\'s own probe draws: r(log d0, log G), variance split of log G into CV and shape', 'sweeps/gap_statistic/gapstat_*.csv', 'Pearson r in logs; variance decomposition', 'post hoc', f'{_GA.model.nunique()} networks')

with open('../main_numbers.tex', 'w') as f:
    f.write('% GENERATED by imagenet/manifest_early.py -- do not edit by hand.\n')
    for k in sorted(OUT):
        f.write(f'\\newcommand{{\\{k}}}{{{OUT[k]}}}\n')
pd.DataFrame(ROWS).to_csv('manifest_main.csv', index=False)
print(f'wrote {len(OUT)} macros to main_numbers.tex and {len(ROWS)} claims to manifest_main.csv')
''',
# ---------------------------------------------------------------- results/readouts/manifest_readouts.py
'results/readouts/manifest_readouts.py': r'''import pandas as pd, numpy as np, glob, os, re
from scipy.special import digamma
from scipy.stats import pearsonr, spearmanr
M='../imagenet/'; kap=lambda n: digamma(2*n)-digamma(n)
err=pd.read_csv(M+'err5_all.csv').drop_duplicates('model').set_index('model').err5
out={}; prov=[]
def mac(name,val,fmt='{:+.2f}',src=''):
    assert re.fullmatch(r'[A-Za-z]+',name), name
    out[name]=fmt.format(val) if not isinstance(val,str) else val; prov.append((name,out[name],src))
def xing(ns, rs):
    ns=np.asarray(ns,float); rs=np.asarray(rs)
    for i in range(len(ns)-1):
        if rs[i]>0 and rs[i+1]<=0:
            t=rs[i]/(rs[i]-rs[i+1]); return float(np.exp(np.log(ns[i])+t*(np.log(ns[i+1])-np.log(ns[i]))))
    return np.nan

d=pd.concat([pd.read_csv(f) for f in glob.glob(M+'sweeps/identity/intr3_*.csv')])
d=d.groupby(['model','design','K','m','n'],as_index=False)[['L','L_shuf','L_meanB','L_mean','L_sep','I_n']].mean(); d['err']=d.model.map(err); d=d[d.err.notna()]
mac('IDNETS',d.model.nunique(),'{:d}','intr3'); mac('IDDESIGNS',d.design.nunique(),'{:d}','intr3')
rmins=[]; gapmax=[]; tags={'four_per_class':'A','K200_m5':'B','K50_m20':'C','strat_K100_m20':'D'}
for des,g in d.groupby('design'):
    m=g.m.iloc[0]; rL=[];prof={}
    for col in ['L','L_shuf','L_meanB','L_sep']:
        ns=[];rs=[]
        for n,h in g.groupby('n'):
            z=np.log(kap(n)/h[col].values); ok=np.isfinite(z); ns.append(n); rs.append(np.corrcoef(z[ok],np.log(h.err.values[ok]))[0,1])
            if col=='L_shuf': rL.append(np.corrcoef(np.log(h.L.values[ok]),np.log(h[col].values[ok]))[0,1])
        prof[col]=(ns,rs)
    rmins.append(min(rL)); gapmax.append(np.max(np.abs(np.array(prof['L'][1])-np.array(prof['L_shuf'][1]))))
    t=tags[des]; mac('IDX'+t+'MEAS',xing(*prof['L']),'{:.1f}','intr3'); mac('IDX'+t+'SHUF',xing(*prof['L_shuf']),'{:.1f}','intr3'); mac('IDX'+t+'MEAN',xing(*prof['L_meanB']),'{:.1f}','intr3')
    xs=xing(*prof['L_sep']); mac('IDX'+t+'SEP', f'{xs:.0f}' if np.isfinite(xs) else 'none','{}','intr3')
    mac('IDRSEP'+t+'EIGHTY',prof['L_sep'][1][-1],'{:+.2f}','intr3')
mac('IDRSHUFMIN',min(rmins),'{:.3f}','intr3: min over ranks and designs of r(log L, log L_shuf)'); mac('IDRSHUFMED',np.median(rmins),'{:.3f}','intr3')
mac('IDGAPMAX',max(gapmax),'{:.2f}','intr3: max |r_meas - r_shuf| over ranks/designs')
g=d[d.design=='strat_K100_m20']
for n,t in ((5,'FIVE'),(10,'TEN')):
    h=g[g.n==n]; mac('IDINTRERR'+t,pearsonr(np.log(h.I_n/n),np.log(h.err))[0],'{:+.3f}','intr3: r(log intruder fraction at n, log err)')

t=pd.read_csv(M+'sweeps/identity/intruder_train4.csv')
def delta(col):
    a=t[t.epoch==48].set_index(['run','n'])[col]; b=t[t.epoch==100].set_index(['run','n'])[col]
    return (np.log(kap(b.index.get_level_values('n').values)/b)-np.log(kap(a.index.get_level_values('n').values)/a)).rename(col)
D=pd.concat([delta(c) for c in ['L','L_shuf','L_meanB','L_sep']],axis=1).dropna()
for c,tg in (('L_shuf','SHUF'),('L_meanB','MEAN'),('L_sep','SEP')):
    mac('IDTRR'+tg,np.corrcoef(D.L,D[c])[0,1],'{:+.2f}','intruder_train4')
R=[];
for run,g2 in D.groupby(level='run'):
    g2=g2.droplevel('run'); R.append((g2.L.idxmin(),g2.L_shuf.idxmin(),g2.L_meanB.idxmin()))
R=np.array(R); mac('IDTRNRUNS',len(R),'{:d}'); mac('IDTRTROUGHEX',int((R[:,0]==R[:,1]).sum()),'{:d}','trough rank exact, shuffled'); mac('IDTRTROUGHONE',int((np.abs(np.log(R[:,1]/R[:,0]))<=np.log(1.5)+1e-9).sum()),'{:d}')
mac('IDTRTROUGHMEANEX',int((R[:,0]==R[:,2]).sum()),'{:d}')

X=pd.read_csv('crossing_at_x.csv'); V=X[(X.src!='LM')&X.x.notna()&(X.m>=2)]; LM=X[(X.src=='LM')&X.x.notna()&(X.m>=2)]
mac('SEENARMS',len(V),'{:d}','crossing_at_x'); mac('SEENMEAN',V.seenfrac_at_x.mean(),'{:.2f}'); mac('SEENSD',V.seenfrac_at_x.std(ddof=1),'{:.2f}'); mac('SEENLO',V.seenfrac_at_x.min(),'{:.2f}'); mac('SEENHI',V.seenfrac_at_x.max(),'{:.2f}')
mac('SEENLM',LM.seenfrac_at_x.median(),'{:.2f}'); mac('SEENLMLO',LM.seenfrac_at_x.min(),'{:.2f}'); mac('SEENLMHI',LM.seenfrac_at_x.max(),'{:.2f}')
mac('SEENKLO',int(V.K.min()),'{:d}'); mac('SEENKHI',int(V.K.max()),'{:d}'); mac('SEENMLO',int(V.m.min()),'{:d}'); mac('SEENMHI',int(V.m.max()),'{:d}'); mac('SEENXLO',V.x.min(),'{:.1f}'); mac('SEENXHI',V.x.max(),'{:.0f}')
S=pd.read_csv('sixty_law_loo.csv')
for c,tg in (('pred_seen','SEEN'),('pred_affineK','AFF'),('pred_power','POW'),('pred_c3','CTHREE')):
    lr=np.abs(np.log(S.x_meas/S[c])); mac('LOO'+tg+'MED',100*(np.exp(np.median(lr))-1),'{:.0f}','LOO median % error'); mac('LOO'+tg+'MAX',100*(np.exp(lr.max())-1),'{:.0f}')

ev=pd.read_csv('vit/vit_err.txt',sep=' ',header=None,names=['model','err5','err1','family','params']).set_index('model')
dv=pd.read_csv('vit/intrV_0_22.csv').groupby(['model','design','K','m','n'],as_index=False)[['L','L_shuf','L_meanB','L_sep','I_n']].mean(); dv['err']=dv.model.map(ev.err5)
mac('VITN',dv.model.nunique(),'{:d}','intrV'); rm=[]; sf=[]
for des,g in dv.groupby('design'):
    m=g.m.iloc[0]; ns=sorted(g.n.unique()); rs=[np.corrcoef(np.log(kap(n)/g[g.n==n].L.values),np.log(g[g.n==n].err.values))[0,1] for n in ns]
    rsh=[np.corrcoef(np.log(kap(n)/g[g.n==n].L_shuf.values),np.log(g[g.n==n].err.values))[0,1] for n in ns]
    rm.append(min(np.corrcoef(np.log(g[g.n==n].L.values),np.log(g[g.n==n].L_shuf.values))[0,1] for n in ns))
    t=tags[des]; mac('VITX'+t+'MEAS',xing(ns,rs),'{:.1f}'); mac('VITX'+t+'SHUF',xing(ns,rsh),'{:.1f}'); mac('VITR'+t+'ONE',rs[0],'{:+.2f}'); mac('VITR'+t+'MAXPOS',max(rs),'{:+.2f}'); mac('VITR'+t+'EIGHTY',rs[-1],'{:+.2f}'); mac('VITR'+t+'MIN',min(rs),'{:+.2f}')
    Ib=g.groupby('n').I_n.mean(); js=np.arange(1,int(max(ns))+1); Ij=np.interp(np.log(js),np.log(np.array(ns,float)),Ib.values); x=xing(ns,rs)
    if np.isfinite(x) and m>1: sf.append(np.interp(x,js,js-Ij)/(m-1))
mac('VITRSHUFMIN',min(rm),'{:.2f}'); mac('VITSEENLO',min(sf),'{:.2f}'); mac('VITSEENHI',max(sf),'{:.2f}')

e=pd.read_csv(M+'traj_csv/upgrades/early_pred.csv'); fin=e.sort_values('epoch').groupby('run').tail(1)
rows=[]
for src,g in fin.groupby('src'):
    E=np.log(g.test_err); rows.append((src,len(g),pearsonr(np.log(g.meas80),E)[0],pearsonr(np.log(g.cen80),E)[0],pearsonr(np.log(g.meas80)-np.log(g.cen80),E)[0]))
f=pd.read_csv(M+'traj_csv/family_decomp.csv'); g=f[(f.src=='p10')&(f.n==80)]; rows.append(('p10',len(g),pearsonr(g.z,np.log(g.err))[0],pearsonr(g.z0,np.log(g.err))[0],pearsonr(g.z-g.z0,np.log(g.err))[0]))
SG=pd.DataFrame(rows,columns=['cohort','N','r_meas','r_cen','r_res']); SG.to_csv('sign_cohorts_training.csv',index=False)
for _,r in SG.iterrows():
    tg={'density':'DENS','interv':'INTERV','wd':'WD','p10':'PTEN'}[r.cohort]; mac('SG'+tg+'N',int(r.N),'{:d}'); mac('SG'+tg+'MEAS',r.r_meas); mac('SG'+tg+'CEN',r.r_cen); mac('SG'+tg+'RES',r.r_res)
t2=pd.read_csv(M+'traj_csv/train_cen.csv'); rm=[];rc=[]
for run,h in t2[(t2.n==80)&(t2.epoch>=10)].groupby('run'):
    rm.append(spearmanr(h.dhat,h.test_err)[0]); rc.append(spearmanr(h.dhat0,h.test_err,nan_policy='omit')[0])
mac('SGTRAINRUNS',len(rm),'{:d}'); mac('SGTRAINMEAS',np.nanmedian(rm)); mac('SGTRAINCEN',np.nanmedian(rc)); mac('SGTRAINCENNEG',int(np.sum(np.array(rc)<0)),'{:d}')

gs=pd.read_csv(M+'sweeps/gap_statistic/gapstat_0_222.csv').groupby(['model','pop','n'],as_index=False)[['G','gbar','dhat0']].mean(); gh=gs[(gs.n==80)&(gs.dhat0>0)&(gs.G>0)]
mac('GAPSLPRODEIGHTY',np.polyfit(np.log(gh.G),np.log(gh.dhat0),1)[0]*np.polyfit(np.log(gh.gbar),np.log(gh.G),1)[0],'{:+.2f}','gapstat: product of slopes')

hf=glob.glob('hrace/hrace_[a-e].csv')
if len(hf)==5:
    exec(open('hr_macros.py').read())
with open('../readouts_numbers.tex','w') as fh:
    fh.write('% GENERATED by readouts/manifest_readouts.py\n')
    for k,v in out.items(): fh.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')
pd.DataFrame(prov,columns=['macro','value','source']).to_csv('manifest_readouts.csv',index=False); print(len(out),'macros written')

rd=pd.concat([pd.read_csv(f) for f in glob.glob('roadmap/interv_dev*.csv')]); E1=rd[rd.exp=='E1']; E1c=rd[rd.exp=='E1cen']; mm_=20
mac('IVNETS',rd.model.nunique(),'{:d}','interventions.py'); mac('IVEQTWENTY',E1.eq20_err.max(),'{:.0e}')
for eps,tg in ((0.1,'A'),(0.3,'B'),(1.0,'C')):
    piv=E1[(E1.n>=mm_)&(E1.eps==eps)].pivot_table(index=['model','n'],columns='t',values='L')
    mac('IVRATIO'+tg,np.median(piv[0.99]/piv[0.0]),'{:.2f}','median L(t=.99)/L(0), n>=m')
    mac('IVMONO'+tg,100*((piv[0.99]<piv[0.9])&(piv[0.9]<piv[0.5])&(piv[0.5]<piv[0.0])).mean(),'{:.0f}')
    for n,tn in ((20,'M'),(80,'FOURM')):
        p2=E1[(E1.n==n)&(E1.eps==eps)].pivot_table(index='model',columns='t',values='L'); mac('IVRATIO'+tg+tn,np.median(p2[0.99]/p2[0.0]),'{:.2f}')
    b=E1[(E1.eps==eps)&(E1.n<=5)].pivot_table(index=['model','n'],columns='t',values='L'); mac('IVBELOW'+tg,np.nanmedian(np.abs(np.log(b[0.99]/b[0.0]))),'{:.3f}','median |log L(.99)/L(0)| at n<=5'); mac('IVBELOWMAX'+tg,np.nanmax(np.abs(np.log(b[0.99]/b[0.0]))),'{:.2f}')
    mac('IVCERT'+tg,100*(E1[(E1.n>=mm_)&(E1.eps==eps)].cert_u<1).mean(),'{:.0f}','% cells n>=m with non-vacuous certificate')
mac('IVCERTU',E1[(E1.n>=mm_)&(E1.eps==1.0)].cert_u.median(),'{:.1f}')
for t,tg in ((0.0,'ZERO'),(0.5,'HALF'),(0.9,'NINE')):
    g=E1[(E1.n>=mm_)&(E1.eps==0.1)&(E1.t==t)]; mac('IVFORM'+tg,np.median(np.abs(np.log(g.L/g.L_formula))),'{:.2f}','median |log L_meas/L_formula|, eps=0.1')
E2=rd[rd.exp=='E2']; base=E2[E2.beta==1.0].set_index(['model','n']).L
for beta,tg in ((0.0,'FLAT'),(2.0,'SHARP')):
    x=E2[E2.beta==beta].set_index(['model','n']).L; r=(np.log(x/base.reindex(x.index))).groupby(level='n').median()
    mac('IVANISO'+tg+'BELOW',-np.median([r[n] for n in (1,2,3,4,5,7)]),'{:+.2f}','median over n<=7 of Δlog dhat'); mac('IVANISO'+tg+'ABOVE',-np.median([r[n] for n in (30,40,60,80)]),'{:+.2f}')
E3=rd[rd.exp=='E3']; meas=E1[(E1.t==0)&(E1.eps==1.0)].set_index(['model','n']).L
for gm,tg in (('A','ISO'),('B','LOWRANK')):
    x=E3[(E3.design=='strat_K100_m20')&(E3.gmodel==gm)].set_index(['model','n']).L; r=np.log(x/meas.reindex(x.index))
    mac('IVGAUSS'+tg+'BELOW',np.median(np.abs(r[r.index.get_level_values('n')<=7])),'{:.2f}'); mac('IVGAUSS'+tg+'ALL',np.median(np.abs(r)),'{:.2f}')
mmx=E3[(E3.design=='four_per_class')&(E3.gmodel=='measured')].set_index(['model','n']).L
for gm,tg in (('A','ISO'),('B','LOWRANK'),('resample_bank','RESAMPLE')):
    x=E3[(E3.design=='four_per_class')&(E3.gmodel==gm)].set_index(['model','n']).L; mac('IVCROSS'+tg,np.nanmedian(np.abs(np.log(x/mmx.reindex(x.index)))),'{:.3f}')
E5=rd[rd.exp=='E5']; mac('IVRHOMED',E5.rho.median(),'{:.2f}'); mac('IVRHOLO',E5.rho.min(),'{:.2f}'); mac('IVRHOHI',E5.rho.max(),'{:.2f}'); mac('IVRHOCOVER',100*((E5.lo<=E5.L0)&(E5.L0<=E5.hi)).mean(),'{:.0f}'); mac('IVRHOWIDTH',np.median(E5.hi/E5.lo),'{:.1f}')
sh=pd.read_csv('roadmap/shapley_density.csv'); mac('SHRUNS',sh.run.nunique(),'{:d}'); mac('SHCHECK',sh.check.max(),'{:.0e}')
g=sh.groupby('n')[['dlogd','phi_mu','phi_s','phi_U']].median()
for n,tn in ((10,'TEN'),(15,'FIFTEEN'),(80,'EIGHTY')):
    mac('SHD'+tn,g.loc[n,'dlogd'],'{:+.2f}'); mac('SHMU'+tn,g.loc[n,'phi_mu'],'{:+.2f}'); mac('SHS'+tn,g.loc[n,'phi_s'],'{:+.2f}'); mac('SHU'+tn,g.loc[n,'phi_U'],'{:+.2f}')
    h=sh[(sh.n==n)&(sh.dlogd.abs()>0.1)]
    for c,tc in (('phi_mu','MU'),('phi_s','S'),('phi_U','U')): mac('SHSHARE'+tc+tn,100*np.median(h[c]/h.dlogd),'{:.0f}')
mac('SHSRATIO',(sh.s_late/sh.s_early).median(),'{:.2f}')

import json as _json
P1=_json.load(open('followup/p1_summary.json'))
names={'R2_M0':'RKNN','R2_M1':'RID','R2_M2':'RBOTH','R2_S0':'RSPL','R2_S2':'RSPLID','dR2_res':'DRRES','dR2_cen':'DRCEN','lofo_R2_M0':'LOFOKNN','lofo_R2_M1':'LOFOID','lofo_R2_M2':'LOFOBOTH','lofo_MAE_M0':'LOFOMAEKNN','lofo_MAE_M2':'LOFOMAEBOTH',
       'boot_dR2':'BDR','boot_dR2_lo':'BDRLO','boot_dR2_hi':'BDRHI','boot_dMAE':'BDMAE','boot_dMAE_lo':'BDMAELO','boot_dMAE_hi':'BDMAEHI','boot_dR2_spline':'BDRSPL','boot_dR2_spline_lo':'BDRSPLLO','boot_dR2_spline_hi':'BDRSPLHI','coef_p':'COEFP','coef_z':'COEFZ','r_pz':'RPZ','nfam':'NFAM','nnets':'NNETS'}
for k,v in P1.items():
    name='PONE'+names[k]
    if k in ('nfam','nnets'): mac(name,int(v),'{:d}','p1')
    elif 'MAE' in k and 'boot' in k: mac(name,v,'{:+.4f}','p1')
    elif 'MAE' in k: mac(name,v,'{:.3f}','p1')
    elif k.startswith(('coef','boot','dR2')): mac(name,v,'{:+.3f}','p1')
    else: mac(name,v,'{:.3f}','p1')

RF=pd.read_csv('followup/reflect_all.csv')
for pop,tg in (('main','DEV'),('NP','CONF')):
    g=RF[RF['pop']==pop]; mac('RF'+tg+'N',g.model.nunique(),'{:d}','reflect')
    for mm_,tm in ((20,''),(5,'FIVE')):
        h=g[g.m==mm_]
        for n_,tn in ((4*mm_,'FOURM'),(mm_//2 if mm_==20 else 3,'HALFM'),(mm_,'M')):
            x=h[h.n==n_]
            if len(x)==0: continue
            mac(f'RF{tg}{tm}ABS{tn}',np.median(np.abs(x.dlogL_reflect)),'{:.3f}'); mac(f'RF{tg}{tm}MED{tn}',x.dlogL_reflect.median(),'{:+.3f}'); mac(f'RF{tg}{tm}NULL{tn}',x.null_absmean.median(),'{:.3f}')
            mac(f'RF{tg}{tm}RATIO{tn}',np.median(np.abs(x.dlogL_reflect))/x.null_absmean.median(),'{:.1f}'); mac(f'RF{tg}{tm}EXCEED{tn}',100*(np.abs(x.dlogL_reflect)>x.null_absmax).mean(),'{:.0f}')
            mac(f'RF{tg}{tm}FLIP{tn}',x.flip_absmed.median(),'{:.3f}'); mac(f'RF{tg}{tm}POS{tn}',100*(x.dlogL_reflect>0).mean(),'{:.0f}')
            rs=np.random.default_rng(0); v=x.dlogL_reflect.values; nl=x.null_absmean.values
            bm=[np.mean(rs.choice(v,len(v))) for _ in range(2000)]; ex=[]
            for _ in range(2000):
                i=rs.integers(0,len(v),len(v)); ex.append(np.mean(np.abs(v[i]))-np.mean(nl[i]))
            mac(f'RF{tg}{tm}MEAN{tn}',v.mean(),'{:+.3f}'); mac(f'RF{tg}{tm}MEANLO{tn}',np.percentile(bm,2.5),'{:+.3f}'); mac(f'RF{tg}{tm}MEANHI{tn}',np.percentile(bm,97.5),'{:+.3f}')
            mac(f'RF{tg}{tm}EXC{tn}',np.mean(ex),'{:+.3f}'); mac(f'RF{tg}{tm}EXCLO{tn}',np.percentile(ex,2.5),'{:+.3f}'); mac(f'RF{tg}{tm}EXCHI{tn}',np.percentile(ex,97.5),'{:+.3f}')
mac('RFINVMAX',max(RF.inv_centroids.max(),RF.inv_gram.max(),RF.inv_class_cov0.max(),RF.inv_nc2.max()),'{:.0e}'); mac('RFROTMAX',RF.dlogL_rot.abs().max(),'{:.0e}')
mac('RFDIMDEV',100*(np.exp(np.median(np.abs(RF[(RF['pop']=='main')&(RF.m==20)&(RF.n==80)].dlogL_reflect)))-1),'{:.0f}','% change in dhat at 4m, dev')
mac('RFDIMHALF',100*(np.exp(np.median(np.abs(RF[(RF['pop']=='main')&(RF.m==20)&(RF.n==10)].dlogL_reflect)))-1),'{:.0f}')
h=RF[(RF.m==20)&(RF.n==80)]
for pop,tg in (('main','DEV'),('NP','CONF')):
    x=h[h['pop']==pop]; mac('RFERR'+tg,np.corrcoef(x.dlogL_reflect,np.log(x.err5))[0,1],'{:+.2f}'); mac('RFCORRORIG'+tg,np.corrcoef(x.logL,np.log(x.err5))[0,1],'{:+.2f}'); mac('RFCORRREFL'+tg,np.corrcoef(x.logL+x.dlogL_reflect,np.log(x.err5))[0,1],'{:+.2f}')

cd_=pd.concat([pd.read_csv(f) for f in glob.glob('roadmap/contr_dev*.csv')]); cd_['abs_err']=np.abs(cd_.dlogd_exact-cd_.dlogd_fd)
mac('CDNETS',cd_.model.nunique(),'{:d}'); mac('CDERRMED',cd_.abs_err.median(),'{:.3f}'); mac('CDERRNINETY',cd_.abs_err.quantile(.9),'{:.2f}'); mac('CDFDMED',np.abs(cd_.dlogd_fd).median(),'{:.2f}')
mac('CDNEG',100*(cd_.dlogd_exact<0).mean(),'{:.0f}','% cells where contraction lowers the estimate')
h=cd_[cd_.dlogd_exact.abs()>0.2]; sh=(h.occ_term/h.dlogd_exact).groupby(h.n).median()
mac('CDOCCSHAREONE',sh[1],'{:.1f}'); mac('CDOCCSHARETEN',sh[10],'{:.1f}'); mac('CDOCCSHAREFOURM',sh[80],'{:.1f}')
mac('CDTHETAFOREIGN',cd_[cd_.n==80].theta_n_foreign.median(),'{:.2f}'); mac('CDTHETAFOREIGNONE',cd_[cd_.n==1].theta_n_foreign.median(),'{:.2f}')
with open('../readouts_numbers.tex','w') as fh:
    fh.write('% GENERATED by readouts/manifest_readouts.py\n')
    for k,v in out.items(): fh.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')
pd.DataFrame(prov,columns=['macro','value','source']).to_csv('manifest_readouts.csv',index=False); print(len(out),'macros written (with roadmap)')
''',
# ---------------------------------------------------------------- results/continuation/manifest_continuation.py
'results/continuation/manifest_continuation.py': r'''import glob, re, numpy as np, pandas as pd
from scipy.special import digamma
kap = lambda n: digamma(2 * n) - digamma(n)
out = {}
def mac(name, val, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', name), name; out[name] = fmt.format(val) if not isinstance(val, str) else val
M = '../imagenet/'; err = pd.read_csv(M + 'err5_all.csv').drop_duplicates('model').set_index('model').err5

T = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'sweeps/identity/intr3_*.csv')], ignore_index=True)
A = T.groupby(['model', 'design', 'K', 'm', 'n']).mean(numeric_only=True).reset_index(); A = A[A.model.isin(err.index)]
lr = np.log(A.L_shuf / A.L); A['absr'] = np.abs(lr); A['bias'] = lr
med = A.groupby(['design', 'n']).absr.median(); mac('PTHREEABSMED', float(med.median()), '{:.2f}'); mac('PTHREEABSMAX', float(med.max()), '{:.2f}')
bias = A.groupby(['design', 'n']).bias.median(); mac('PTHREEBIASABOVE', float(bias[[n >= m for (d, n), m in zip(bias.index, A.groupby(['design', 'n']).m.first())]].median()), '{:+.2f}')
mac('PTHREEBIASBELOW', float(bias[[n < m / 2 for (d, n), m in zip(bias.index, A.groupby(['design', 'n']).m.first())]].median()), '{:+.2f}')

d = pd.concat([pd.read_csv(f) for f in glob.glob('../readouts/hrace/hrace_[a-e].csv')])
num = [c for c in d.columns if c not in ('model', 'pop', 'draw')]
g = d.groupby(['model', 'pop'], as_index=False)[num].mean(); g = g[(g['pop'] != 'VIT') & (g.err5 > 0) & g.knn1_strat.notna() & (g.dhat_n10 > 0)].copy()
g['y'] = np.log(g.err5); g['p'] = np.log(np.clip(1 - g.knn1_strat, 1e-4, None)); g['z'] = np.log(g.dhat_n10); g['zres'] = np.log(g.dhatres_n9); g['zcen'] = np.log(g.dhat0_n80)
def fit_pred(Xtr, ytr, Xte):
    A_ = np.column_stack([np.ones(len(Xtr)), Xtr]); b, *_ = np.linalg.lstsq(A_, ytr, rcond=None); return np.column_stack([np.ones(len(Xte)), Xte]) @ b
def r2(y, yh): return 1 - np.sum((y - yh) ** 2) / np.sum((y - y.mean()) ** 2)
def mae(y, yh): return float(np.mean(np.abs(y - yh)))
tr = g[g['pop'] == 'main']; te = g[g['pop'] != 'main']; y = te.y.values
P = {k: fit_pred(tr[c].values, tr.y.values, te[c].values) for k, c in (('M0', ['p']), ('M1', ['z']), ('M2', ['p', 'z']), ('M2b', ['p', 'zres']), ('M2c', ['p', 'zcen']))}
mac('PONENTR', str(len(tr)), '{}'); mac('PONENTE', str(len(te)), '{}')
for k, t in (('M0', 'KNN'), ('M1', 'DIM'), ('M2', 'BOTH'), ('M2b', 'BOTHRES'), ('M2c', 'BOTHCEN')):
    mac('PONERSQ' + t, r2(y, P[k]), '{:.3f}'); mac('PONEMAE' + t, mae(y, P[k]), '{:.3f}')
rs = np.random.default_rng(0)
def paired(a, b, B=2000):
    d2 = []; dm = []
    for _ in range(B):
        i = rs.integers(0, len(y), len(y)); d2.append(r2(y[i], P[b][i]) - r2(y[i], P[a][i])); dm.append(mae(y[i], P[a][i]) - mae(y[i], P[b][i]))
    return np.percentile(d2, [2.5, 50, 97.5]), np.percentile(dm, [2.5, 50, 97.5])
d2, dm = paired('M0', 'M2'); mac('PONEDRSQ', d2[1], '{:+.3f}'); mac('PONEDRSQLO', d2[0], '{:+.3f}'); mac('PONEDRSQHI', d2[2], '{:+.3f}'); mac('PONEDMAE', dm[1], '{:+.3f}'); mac('PONEDMAELO', dm[0], '{:+.3f}'); mac('PONEDMAEHI', dm[2], '{:+.3f}')
d2, dm = paired('M0', 'M2b'); mac('PONEDRSQRES', d2[1], '{:+.3f}'); mac('PONEDRSQRESLO', d2[0], '{:+.3f}'); mac('PONEDRSQRESHI', d2[2], '{:+.3f}')
d2, dm = paired('M0', 'M2c'); mac('PONEDRSQCEN', d2[1], '{:+.3f}'); mac('PONEDRSQCENLO', d2[0], '{:+.3f}'); mac('PONEDRSQCENHI', d2[2], '{:+.3f}')

def spl(p, kn):
    k1, k2, k3 = kn; tp = lambda x, k: np.clip(x - k, 0, None) ** 3
    return np.column_stack([p, (tp(p, k1) - tp(p, k3)) / (k3 - k1) - (tp(p, k2) - tp(p, k3)) / (k3 - k2)])
kn = np.quantile(tr.p, [0.1, 0.5, 0.9]); P['S0'] = fit_pred(spl(tr.p.values, kn), tr.y.values, spl(te.p.values, kn)); P['S1'] = fit_pred(np.column_stack([spl(tr.p.values, kn), tr.z.values]), tr.y.values, np.column_stack([spl(te.p.values, kn), te.z.values]))
mac('PONERSQSPL', r2(y, P['S0']), '{:.3f}'); mac('PONERSQSPLZ', r2(y, P['S1']), '{:.3f}'); d2, dm = paired('S0', 'S1'); mac('PONEDRSQSPL', d2[1], '{:+.3f}'); mac('PONEDRSQSPLLO', d2[0], '{:+.3f}'); mac('PONEDRSQSPLHI', d2[2], '{:+.3f}')

g['fam'] = g.model.str.replace(r'[\d._].*$', '', regex=True).values; fams = sorted(g.fam.unique()); perm = np.random.default_rng(1).permutation(len(fams)); g['fold'] = g.fam.map({fams[i]: perm[i] % 5 for i in range(len(fams))})
mac('PONEFAMS', str(len(fams)), '{}'); cv = {k: [] for k in ('M0', 'M2')}
for f in range(5):
    a = g[g.fold != f]; b = g[g.fold == f]
    cv['M0'].append(r2(b.y.values, fit_pred(a[['p']].values, a.y.values, b[['p']].values))); cv['M2'].append(r2(b.y.values, fit_pred(a[['p', 'z']].values, a.y.values, b[['p', 'z']].values)))
mac('PONECVKNN', float(np.mean(cv['M0'])), '{:.3f}'); mac('PONECVBOTH', float(np.mean(cv['M2'])), '{:.3f}'); mac('PONECVWINS', str(int(sum(b > a for a, b in zip(cv['M0'], cv['M2'])))), '{}')
base = open('../readouts_numbers.tex').read()
with open('../continuation_numbers.tex', 'w') as f:
    f.write(base.rstrip() + '\n% ---- additions (continuation/manifest_continuation.py) ----\n')
    for k, v in out.items(): f.write('\\newcommand{\\%s}{%s}\n' % (k, v))
print('wrote', len(out), 'macros on top of readouts_numbers')
''',
# ---------------------------------------------------------------- results/gap_null/manifest_gap_null.py
'results/gap_null/manifest_gap_null.py': r'''import re, json, numpy as np, pandas as pd, subprocess, os
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
subprocess.run(['python', 'manifest_continuation.py'], cwd=os.path.join(root, 'continuation'), check=True, capture_output=True)
subprocess.run(['python', 'summarize.py'], cwd=os.path.join(root, 'continuation', 'continuation'), check=True, capture_output=True)
subprocess.run(['python', 'gapnull.py'], cwd=here, check=True, capture_output=True)
base = open(os.path.join(root, 'continuation_numbers.tex')).read().rstrip()
ct = open(os.path.join(root, 'continuation', 'continuation', 'continuation_macros.tex')).read()
ct = re.sub(r'(\\newcommand\{\\[A-Z]+?)10\}', r'\1TEN}', ct); ct = re.sub(r'(\\newcommand\{\\[A-Z]+?)80\}', r'\1EIGHTY}', ct)
assert not re.search(r'\\newcommand\{\\[A-Za-z]*[0-9]', ct)
out = {}
def mac(name, val, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', name), name; out[name] = fmt.format(val) if not isinstance(val, str) else val
num = dict(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}\{([^}]*)\}', open(os.path.join(root, 'main_numbers.tex')).read()))

T = pd.read_csv(os.path.join(here, 'gapnull.csv')); cvlo, cvhi = float(num['CVLO']), float(num['CVHI'])
rs, sl = [], []
for fam, g in T.groupby('family'):
    rs.append(np.corrcoef(g.log_G, g.log_dcen)[0, 1]); sl.append(np.polyfit(g.log_G, g.log_dcen, 1)[0])
mac('GNULLRMIN', min(rs), '{:+.4f}'); mac('GNULLRMAX', max(rs), '{:+.4f}'); mac('GNULLSLLO', min(sl), '{:+.2f}'); mac('GNULLSLHI', max(sl), '{:+.2f}')
g = T[(T.cv >= cvlo) & (T.cv <= cvhi)]; mac('GNULLNMATCH', str(len(g)), '{}'); mac('GNULLSLMATCH', np.polyfit(g.log_G, g.log_dcen, 1)[0], '{:+.2f}'); mac('GNULLRMATCH', np.corrcoef(g.log_G, g.log_dcen)[0, 1], '{:+.4f}')
mac('GNULLNDRAW', str(len(T)), '{}')

mac('KAFFPREDONE', float(num['KAFFB']) + float(num['KAFFA']) * 999, '{:.2f}')
mac('KAFFMISSONE', 100 * abs(float(num['KAFFB']) + float(num['KAFFA']) * 999 - float(num['XRATIOA'])) / float(num['XRATIOA']), '{:.0f}')

C = os.path.join(root, 'continuation', 'continuation')
br = pd.read_csv(os.path.join(C, 'c1_by_rank.csv')); x = br[(br.bank == 'A') & (br.cohort == 'all')].set_index('n')
mac('CTCEBELOWLO', float(x.loc[[1, 2, 3, 5, 9, 10], 'med_ce'].min()), '{:+.2f}'); mac('CTCEBELOWHI', float(x.loc[[1, 2, 3, 5, 9, 10], 'med_ce'].max()), '{:+.2f}')
mac('CTCEABOVELO', float(x.loc[[20, 40, 80], 'med_ce'].max()), '{:+.2f}'); mac('CTCEABOVEHI', float(x.loc[[20, 40, 80], 'med_ce'].min()), '{:+.2f}')
mac('CTRCEERR', float(x.loc[80, 'r_ce_err']), '{:+.2f}'); mac('CTROERR', float(x.loc[80, 'r_o_err']), '{:+.2f}')
nn = pd.read_csv(os.path.join(C, 'c1_n9_n10.csv')); a = nn[nn.bank == 'A'].set_index('n')
mac('CTONINEA', float(a.loc[9, 'med_o']), '{:+.3f}'); mac('CTOTENA', float(a.loc[10, 'med_o']), '{:+.3f}')
mac('CTONEGLO', 100 * float(nn[nn.bank.isin(['A', 'B'])].frac_o_neg.min()), '{:.0f}'); mac('CTONEGHI', 100 * float(nn[nn.bank.isin(['A', 'B'])].frac_o_neg.max()), '{:.0f}')
mac('CTPUREWINNINE', 100 * float(a.loc[9, 'pure_window_frac_s1']), '{:.0f}'); mac('CTPUREWINTEN', 100 * float(a.loc[10, 'pure_window_frac_s1']), '{:.0f}')
fl = pd.read_csv(os.path.join(C, 'c1_identification_floor.csv')).set_index('n')
for n, tg in ((80, 'FOURM'), (9, 'NINE'), (1, 'ONE')): mac('CTFLOORRMS' + tg, float(fl.loc[n, 'rms_o']), '{:.3f}')
import glob as _g
D = pd.concat([pd.read_csv(f) for f in _g.glob(os.path.join(C, 'cpath_s*.csv')) if 'queries' not in f and 'smoke' not in f]); D = D[(D.method == 'real') & (D.bank == 'A')]
for sv, tg in ((1.0, 'ONE'), (0.0, 'ZERO'), (-1.0, 'MONE')):
    y = D[D.s == sv].groupby('model').first(); mac('CTKNNERRS' + tg, float(y.knn1_err.median()), '{:.3f}'); mac('CTPRS' + tg, float(y.spec_PR.median()), '{:.0f}')
c2 = json.load(open(os.path.join(C, 'c2_summary.json'))); mac('CTCTWOCELLS', str(int(c2['gate']['cells'])), '{}'); mac('CTCTWOLDLO', c2['gate']['loss_diff_lo'], '{:.4f}'); mac('CTCTWOLDHI', c2['gate']['loss_diff_hi'], '{:.4f}')
E = pd.read_csv(os.path.join(C, 'c2_cells.csv')); cnt = E.groupby('cohort').model.nunique()
mac('CTCTWODEV', str(int(cnt['dev24'])), '{}'); mac('CTCTWOFAM', str(int(cnt['fam'])), '{}'); mac('CTCTWONP', str(int(cnt['np'])), '{}'); mac('CTCTWOHELD', str(int(cnt['fam'] + cnt['np'])), '{}')
xx = E[(E.eps == .3) & (E.delta == .3) & (E.n == 80) & (E.cohort != 'dev24')]; mac('CTERRTEPSTHR', float(xx.err_tangent.abs().median()), '{:.3f}'); mac('CTERRFEPSTHR', float(xx.err_frozen.abs().median()), '{:.3f}')
fm = pd.read_csv(os.path.join(C, 'family_map.csv')); fm = fm[fm['pop'] != 'VIT']; vc = fm.fam_broad.value_counts(); mac('CTLINTOPTHREE', str(int(vc.iloc[:3].sum())), '{}'); mac('CTLINN', str(int(len(fm))), '{}')
rp = pd.read_csv(os.path.join(C, 'c3_repeated_splits_bankA.csv')); mac('CTREPRPLUSLO', 100 * float(rp['B0->R+'].min()), '{:.0f}'); mac('CTREPRPLUSHI', 100 * float(rp['B0->R+'].max()), '{:.0f}'); mac('CTREPCLO', 100 * float(rp['B2->C'].min()), '{:.0f}'); mac('CTREPCHI', 100 * float(rp['B2->C'].max()), '{:.0f}')
inf = pd.read_csv(os.path.join(C, 'c3_influence_bankA_fam_broad.csv')).set_index('fam'); mac('CTVITLINN', str(int(inf.loc['vit', 'n'])), '{}'); mac('CTCWITHOUTVIT', 100 * float(inf.loc['vit', 'relMSE_without']), '{:+.0f}')

s = open(os.path.join(root, 'hr_table.tex')).read()
s = s.replace("% GENERATED by readouts/manifest_readouts.py", "% GENERATED by readouts/manifest_readouts.py; labels column added by gap_null/manifest_gap_null.py")
s = re.sub(r"\\begin\{tabular\}\{@\{\}p\{[0-9.]+cm\}rrrrr@\{\}\}", "\\\\begin{tabular}{@{}p{2.9cm}rrrrrc@{}}", s)
s = s.replace("held-out $R^2$ & ViT\\\\", "held-out $R^2$ & ViT & labels\\\\")
rows = []
for line in s.split('\n'):
    if line.count('&') == 5 and line.rstrip().endswith('\\\\'):
        nm = line.split('&')[0].lower(); free = ('dhat' in nm and 'res' not in nm and 'cen' not in nm) or any(k in nm for k in ('participation', 'rankme', 'spectral', 'decay', 'alpha'))
        line = line.rstrip()[:-2] + ' & ' + ('no' if free else 'yes') + '\\\\'
    rows.append(line)
s = '\n'.join(rows).replace("Accuracy-type predictors enter as $\\log(1-\\text{acc})$.", "Accuracy-type predictors enter as $\\log(1-\\text{acc})$; ``labels'' says whether the statistic uses the probe labels.")
open(os.path.join(root, 'hr_table_b.tex'), 'w').write(s)
with open(os.path.join(root, 'gap_null_numbers.tex'), 'w') as f:
    f.write(base + '\n% ---- continuation macros (continuation/continuation/summarize.py; 10->TEN, 80->EIGHTY) ----\n' + ct)
    f.write('% ---- additions (gap_null/manifest_gap_null.py) ----\n')
    for k, v in out.items(): f.write('\\newcommand{\\%s}{%s}\n' % (k, v))
names = re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', open(os.path.join(root, 'gap_null_numbers.tex')).read())
assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1]
print('gap_null_numbers.tex:', len(names), 'macros;', len(out), 'new'); print(out)
''',
# ---------------------------------------------------------------- results/significance/manifest_significance.py
'results/significance/manifest_significance.py': r'''import re, json, numpy as np, pandas as pd, subprocess, os
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
subprocess.run(['python', 'manifest_gap_null.py'], cwd=os.path.join(root, 'gap_null'), check=True, capture_output=True)
base = open(os.path.join(root, 'gap_null_numbers.tex')).read().rstrip()
out = {}
def mac(name, val, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', name), name; out[name] = fmt.format(val) if not isinstance(val, str) else val
R = os.path.join(root, 'continuation', 'continuation', 'round2'); S = json.load(open(os.path.join(R, 'r2_summary.json')))
st = pd.DataFrame(S['stress'])
def cell(d, n): return st[(st.delta == d) & (st.n == n)].iloc[0]
mac('RTNETS', str(int(cell(.1, 80).nets)), '{}'); mac('RTFAMS', str(int(cell(.1, 80).fams)), '{}')
for d, tg in ((.1, 'PONE'), (.3, 'PTHR'), (1.0, 'FULL')):
    c = cell(d, 80); mac('RT' + tg + 'ERR', float(c.med_err), '{:.4f}' if d < 1 else '{:.3f}'); mac('RT' + tg + 'NINETY', float(c.p90), '{:.3f}'); mac('RT' + tg + 'VALID', 100 * float(c.valid), '{:.0f}')
    mac('RT' + tg + 'ZEROTH', float(c.ratio_vs_zeroth), '{:.2f}'); mac('RT' + tg + 'ZEROTHLO', float(c.r0_lo), '{:.2f}'); mac('RT' + tg + 'ZEROTHHI', float(c.r0_hi), '{:.2f}')
    mac('RT' + tg + 'CALIB', float(c.ratio_vs_calibrated), '{:.2f}'); mac('RT' + tg + 'RADIUS', 100 * float(c.radius_le_p1), '{:.0f}'); mac('RT' + tg + 'WIDTH', float(c.width_med), '{:.2f}'); mac('RT' + tg + 'MOVE', float(c.move_med), '{:.3f}')
c = cell(1.0, 10); mac('RTFULLTENERR', float(c.med_err), '{:.3f}'); mac('RTFULLTENVALID', 100 * float(c.valid), '{:.0f}')
mac('RTALLPASS', str(int(st[st.delta < 1].gate_pass.sum())), '{}'); mac('RTALLCELLS', str(int((st.delta < 1).sum())), '{}')
for n, tg in ((10, 'TEN'), (80, 'EIGHTY')):
    c4 = S[f'c4_n{n}']; mac('CFN', str(int(c4['nets'])), '{}'); mac('CFMED' + tg, float(c4['med']), '{:.3f}'); mac('CFSPNULL' + tg, float(c4['sp_null']), '{:.2f}'); mac('CFSPALIGN' + tg, float(c4['sp_align']), '{:.2f}')
g = pd.DataFrame(S['g1'])
def gc(e, n): return g[(g.eps == e) & (g.n == n)].iloc[0]
c = gc(.03, 80); mac('GONEFIRST', float(c['first']), '{:.2f}'); mac('GONECOV', float(c['cov']), '{:.2f}'); mac('GONEREF', float(c['ref']), '{:.2f}'); mac('GONECOVNINETY', float(c['cov_p90']), '{:.2f}'); mac('GONEREFNINETY', float(c['ref_p90']), '{:.2f}')
mac('GONEFIRSTUNDER', 100 * (1 - float(c['first_sign'])), '{:.0f}'); mac('GONEPARSHARE', 100 * float(c['par_share']), '{:.0f}')
c = gc(1.0, 80); mac('GONEFIRSTFULL', float(c['first']), '{:.2f}'); mac('GONECOVFULL', float(c['cov']), '{:.2f}'); mac('GONEREFFULL', float(c['ref']), '{:.2f}')
mac('GONECOVLO', float(g[g.eps <= .3]['cov'].min()), '{:.2f}'); mac('GONECOVHI', float(g[g.eps <= .3]['cov'].max()), '{:.2f}'); mac('GONEREFLO', float(g[g.eps <= .3]['ref'].min()), '{:.2f}'); mac('GONEREFHI', float(g[g.eps <= .3]['ref'].max()), '{:.2f}')
h = pd.DataFrame(S['h1'])
def hc(hh, q): return h[(h.h == hh) & (h.q == q)].iloc[0]
hs = pd.read_csv(os.path.join(R, 'h1_hstar.csv')); mac('HONEHSTARMED', float(hs.hstar.median()), '{:.0f}'); mac('HONEHSTARQLO', float(hs.hstar.quantile(.25)), '{:.0f}'); mac('HONEHSTARQHI', float(hs.hstar.quantile(.75)), '{:.0f}'); mac('HONERESOLVED', 100 * float(hs.resolved_at_30.mean()), '{:.0f}'); mac('HONEHSTARMAX', float(hs.hstar.max()), '{:.0f}')
mac('HONENOISEONE', float(hc(1, '1,2').noise_over_gap_med), '{:.1f}'); mac('HONENOISEEIGHT', float(hc(8, '1,2').noise_over_gap_med), '{:.1f}'); mac('HONENOISETHIRTY', float(hc(30, '1,2').noise_over_gap_med), '{:.1f}')
mac('HONEDLOGONE', float(hc(1, '1,2').med_dlog_vs_h30), '{:+.2f}'); mac('HONEDLOGFIFTEEN', float(hc(15, '1,2').med_dlog_vs_h30), '{:+.2f}')
mac('HONERERRONE', float(hc(1, '1,2').r_err), '{:+.2f}'); mac('HONERERRTHIRTY', float(hc(30, '1,2').r_err), '{:+.2f}'); mac('HONERERRFOURONE', float(hc(1, '4,8').r_err), '{:+.2f}'); mac('HONERERRFOURTHIRTY', float(hc(30, '4,8').r_err), '{:+.2f}')
mac('HONESPONE', float(hc(1, '1,2').spearman_vs_h30), '{:.2f}'); mac('HONESPFIFTEEN', float(hc(15, '1,2').spearman_vs_h30), '{:.2f}')
mac('HONEMIXSPTEN', float(hc(1, 'mixed n=10').spearman_vs_h30), '{:.2f}'); mac('HONEMIXSPEIGHTY', float(hc(1, 'mixed n=80').spearman_vs_h30), '{:.2f}'); mac('HONEMIXSPEIGHTYEIGHT', float(hc(8, 'mixed n=80').spearman_vs_h30), '{:.2f}')
with open(os.path.join(root, 'significance_numbers.tex'), 'w') as f:
    f.write(base + '\n% ---- additions (significance/manifest_significance.py; round-2 continuation) ----\n')
    for k, v in out.items(): f.write('\\newcommand{\\%s}{%s}\n' % (k, v))
names = re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', open(os.path.join(root, 'significance_numbers.tex')).read())
assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1]
print('significance_numbers.tex:', len(names), 'macros;', len(out), 'new'); print(out)
''',
# ---------------------------------------------------------------- results/significance_summary/manifest_significance_summary.py
'results/significance_summary/manifest_significance_summary.py': r'''import re, subprocess, os, numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here); SIG = os.path.join(root, 'significance', 'sig')
subprocess.run(['python', 'manifest_significance.py'], cwd=os.path.join(root, 'significance'), check=True, capture_output=True)
base = open(os.path.join(root, 'significance_numbers.tex')).read().rstrip(); out = {}
def mac(name, val, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', name), name; out[name] = fmt.format(val) if not isinstance(val, str) else val
W = {9: 'NINE', 10: 'TEN', 20: 'TWENTY', 40: 'FORTY', 80: 'EIGHTY'}; DW = {0.95: 'PNINEFIVE', 0.9: 'PNINE', 0.8: 'PEIGHT', 0.7: 'PSEVEN', 0.5: 'PFIVE'}

E1 = pd.read_csv(os.path.join(SIG, 'e1_summary.csv')); F1 = pd.concat([pd.read_csv(f) for f in sorted(__import__('glob').glob(os.path.join(SIG, 'out', 'e1_*.csv')))]).drop_duplicates(['model', 'delta'])
mac('NATNETS', str(F1.model.nunique()), '{}'); mac('NATDEV', str(F1[F1['pop'] == 'main'].model.nunique()), '{}'); mac('NATCONF', str(F1[F1['pop'] != 'main'].model.nunique()), '{}')
for _, r in E1.iterrows():
    n, d = int(r.n), float(r.delta)
    if n not in (10, 80) or d not in DW: continue
    t = W[n] + DW[d]
    mac('NATMOVE' + t, r.true_change_med, '{:.3f}'); mac('NATERR' + t, r.tangent1_err_med, '{:.4f}'); mac('NATZEROTH' + t, r.zeroth1_err_med, '{:.4f}'); mac('NATSIMP' + t, r.simplex_tangent_err_med, '{:.3f}'); mac('NATLIN' + t, r.endpoint_linear_err_med, '{:.3f}')
    mac('NATSIGN' + t, 100 * r.tangent1_sign_acc, '{:.0f}'); mac('NATREL' + t, 100 * r.tangent1_relerr_med, '{:.0f}'); mac('NATCERT' + t, 100 * r.cert_le_p1, '{:.0f}'); mac('NATCONTAIN' + t, 100 * r.contain, '{:.0f}')

conf = F1[F1['pop'] != 'main']
for d, t in ((0.9, 'PNINE'), (0.7, 'PSEVEN'), (0.8, 'PEIGHT')):
    g = conf[conf.delta == d]
    if len(g):
        err = np.log(g.L1_n80 / g.L_n80).abs(); mv = np.log(g.L_n80 / g.Lone_n80).abs()
        mac('NATCONFERR' + t, float(err.median()), '{:.4f}'); mac('NATCONFMOVE' + t, float(mv.median()), '{:.3f}'); mac('NATCONFCERT' + t, 100 * float((g.certrad_n80 <= .1).mean()), '{:.0f}'); mac('NATCONFCONTAIN' + t, 100 * float(g.contain_n80.mean()), '{:.0f}')
        sg = np.log(g.L1_n80 / g.Lone_n80); mac('NATCONFSIGN' + t, 100 * float((np.sign(sg) == np.sign(np.log(g.L_n80 / g.Lone_n80))).mean()), '{:.0f}')
        mac('NATCONFLIN' + t, float(np.log(g.Llin_n80 / g.L_n80).abs().median()), '{:.3f}')

T = pd.read_csv(os.path.join(SIG, 'e2_cells.csv')); mac('TRJRUNS', str(T.run.nunique()), '{}'); mac('TRJFAMS', str(T.family.nunique()), '{}'); mac('TRJPAIRS', str(int(len(T[T.n == 10]))), '{}')
CONF = T.family.str.contains('vgg11_wd|vgg11_ls|cifar10_resnet18_wd|cifar10_resnet18_ls')
for n in (2, 9, 10, 20, 80):
    v = T[T.n == n].dropna(subset=['zref']); mac('TRJRLEVEL' + W.get(n, 'TWO'), float(np.corrcoef(v.z, v.zref)[0, 1]), '{:.3f}'); mac('TRJLEVELERR' + W.get(n, 'TWO'), float(np.abs(v.z - v.zref).median()), '{:.3f}')
    b = v[np.abs(v.dz) > .05]
    mac('TRJSIGN' + W.get(n, 'TWO'), 100 * float((np.sign(b.dz) == np.sign(b.dzref)).mean()), '{:.0f}'); mac('TRJERR' + W.get(n, 'TWO'), float(np.abs(b.dz - b.dzref).median()), '{:.3f}'); mac('TRJNOCHANGE' + W.get(n, 'TWO'), float(np.abs(b.dz).median()), '{:.3f}')
    bx = b.dropna(subset=['dzextrap']); mac('TRJEXTRAP' + W.get(n, 'TWO'), float(np.abs(bx.dz - bx.dzextrap).median()), '{:.3f}'); mac('TRJEXTRAPSIGN' + W.get(n, 'TWO'), 100 * float((np.sign(bx.dz) == np.sign(bx.dzextrap)).mean()), '{:.0f}')
    if 'dzc' in b and b.dzc.notna().sum() > 4:
        bc = b.dropna(subset=['dzc']); mac('TRJCOMP' + W.get(n, 'TWO'), float(np.abs(bc.dz - bc.dzc).median()), '{:.3f}'); mac('TRJCOMPSIGN' + W.get(n, 'TWO'), 100 * float((np.sign(bc.dz) == np.sign(bc.dzc)).mean()), '{:.0f}')
for n in (9, 20, 80):
    g = T[(T.n == n) & T.disagree.notna()]; d = g[g.disagree == True].dropna(subset=['dzref'])
    mac('TRJDISFRAC' + W[n], 100 * len(d) / max(len(g), 1), '{:.0f}'); mac('TRJDISRUNS' + W[n], str(d.run.nunique()), '{}')
    if len(d) > 4:
        mac('TRJDISDZ' + W[n], float(np.abs(d.dz).median()), '{:.3f}'); mac('TRJDISDZC' + W[n], float(np.abs(d.dzc).median()), '{:.3f}'); mac('TRJDISREF' + W[n], float(np.abs(d.dz - d.dzref).median()), '{:.3f}'); mac('TRJDISCOMP' + W[n], float(np.abs(d.dz - d.dzc).median()), '{:.3f}'); mac('TRJDISSIGN' + W[n], 100 * float((np.sign(d.dz) == np.sign(d.dzref)).mean()), '{:.0f}')
    c = g[((g.dz < -.05) & (g.dzc > .05)) | ((g.dz > .05) & (g.dzc < -.05))]; mac('TRJCONFLICT' + W[n], 100 * len(c) / max(len(g), 1), '{:.0f}'); mac('TRJCONFLICTRUNS' + W[n], str(c.run.nunique()), '{}')
    if len(c) > 4: mac('TRJCONFLICTSIGN' + W[n], 100 * float((np.sign(c.dz) == np.sign(c.dzref)).mean()), '{:.0f}')
if CONF.any():
    for n in (10, 80):
        b = T[CONF & (T.n == n) & (np.abs(T.dz) > .05)].dropna(subset=['dzref']); mac('TRJCONFSIGN' + W[n], 100 * float((np.sign(b.dz) == np.sign(b.dzref)).mean()), '{:.0f}'); mac('TRJCONFERR' + W[n], float(np.abs(b.dz - b.dzref).median()), '{:.3f}'); mac('TRJCONFNOCHANGE' + W[n], float(np.abs(b.dz).median()), '{:.3f}')
    mac('TRJCONFRUNS', str(T[CONF].run.nunique()), '{}')
E4 = pd.read_csv(os.path.join(SIG, 'e4_summary.csv'))
for n in (10, 80):
    e = E4[E4.n == n].set_index('epoch')
    for ep, t in ((0, 'INIT'), (1, 'ONE'), (100, 'END')):
        if ep in e.index: mac('ODD' + W[n] + t, float(e.loc[ep, 'o']), '{:+.3f}'); mac('ODDNULL' + W[n] + t, float(e.loc[ep, 'o_gauss']), '{:.3f}'); mac('ODDNEG' + W[n] + t, 100 * float(e.loc[ep, 'frac_o_neg']), '{:.0f}'); mac('EVEN' + W[n] + t, float(e.loc[ep, 'abs_ce']), '{:.3f}'); mac('EVENNULL' + W[n] + t, float(e.loc[ep, 'ce_gauss']), '{:.3f}')
    mac('ODDPEAKEPOCH' + W[n], str(int(e.abs_o.idxmax())), '{}'); mac('ODDPEAK' + W[n], float(e.abs_o.max()), '{:.3f}')

E3 = pd.read_csv(os.path.join(SIG, 'e3_results2.csv')); P = E3[E3.group == 'pooled'].set_index(['epoch', 'model'])
for e, t in ((5, 'FIVE'), (8, 'EIGHT'), (12, 'TWELVE')):
    mac('EPCURVE' + t, float(P.loc[(e, 'curve'), 'spearman']), '{:.2f}'); mac('EPTIGHT' + t, float(P.loc[(e, 'curve+tight'), 'spearman']), '{:.2f}'); mac('EPGEO' + t, float(P.loc[(e, 'tight'), 'spearman']), '{:.2f}')
fam = E3[(E3.group != 'pooled') & (E3.epoch == 8)].pivot(index='group', columns='model', values='spearman'); gain = fam['curve+tight'] - fam['curve']
mac('EPFAMGAIN', str(int((gain > .05).sum())), '{}'); mac('EPFAMLOSS', str(int((gain < -.05).sum())), '{}'); mac('EPFAMN', str(len(gain)), '{}'); mac('EPNRUNS', str(int(E3[E3.group == 'pooled'].n.max())), '{}')

p0 = os.path.join(SIG, 'e0_summary.csv')
if os.path.exists(p0):
    E0 = pd.read_csv(p0).set_index(['src', 'cohort'])
    for src, s in (('train', 'TRAIN'), ('val', 'VAL')):
        for coh, c in (('thirteen', 'THIRTEEN'), ('all_tv', 'ALL')):
            if (src, coh) in E0.index:
                r = E0.loc[(src, coh)]; mac('BRIDGE' + s + c + 'N', str(int(r.N)), '{}'); mac('BRIDGE' + s + c + 'ONE', float(r.n1), '{:+.2f}'); mac('BRIDGE' + s + c + 'EIGHTY', float(r.n80), '{:+.2f}'); mac('BRIDGE' + s + c + 'TWONN', float(r.twonn_fit), '{:+.2f}'); mac('BRIDGE' + s + c + 'TEN', float(r.n10), '{:+.2f}')
with open(os.path.join(root, 'significance_summary_numbers.tex'), 'w') as f:
    f.write(base + '\n% ---- additions (significance_summary/manifest_significance_summary.py; significance/sig) ----\n')
    for k, v in out.items(): f.write('\\newcommand{\\%s}{%s}\n' % (k, v))
names = re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', open(os.path.join(root, 'significance_summary_numbers.tex')).read()); assert len(names) == len(set(names))
print('significance_summary_numbers.tex:', len(names), 'macros;', len(out), 'new'); print({k: v for k, v in out.items() if k.startswith(('NATCONF', 'TRJCONF', 'BRIDGE', 'EP'))})
''',
# ---------------------------------------------------------------- results/reversal_tests/manifest_reversal.py
'results/reversal_tests/manifest_reversal.py': r'''import glob, os, re, subprocess
import numpy as np, pandas as pd

here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
OUT, SIG = os.path.join(here, 'out'), os.path.join(here, 'sig')
subprocess.run(['python', 'manifest_significance_summary.py'], cwd=os.path.join(root, 'significance_summary'), check=True,
               capture_output=True)
base = open(os.path.join(root, 'significance_summary_numbers.tex')).read().rstrip()
existing = set(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', base))
out, over = {}, {}

def mac(name, val, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', name), name
    v = val if isinstance(val, str) else fmt.format(val)
    (over if name in existing else out)[name] = v

BS = chr(92)
W = {9: 'NINE', 10: 'TEN', 20: 'TWENTY', 40: 'FORTY', 80: 'EIGHTY'}
DW = {0.95: 'PNINEFIVE', 0.9: 'PNINE', 0.8: 'PEIGHT', 0.7: 'PSEVEN', 0.5: 'PFIVE'}

P = pd.read_csv(os.path.join(SIG, 'e1_pairs.csv'))
S1 = pd.read_csv(os.path.join(SIG, 'e1_summary.csv')).set_index('n')
mac('ERUNS', str(P.run.nunique()), '{}')
mac('ELEVELS', str(int(P.groupby('run').e1.nunique().sum() + P.run.nunique())), '{}')
mac('ECPAIRS', str(int(len(P[P.n == 20]))), '{}')
r = S1.loc[20]
mac('EELIG', str(int(r.eligible)), '{}')
mac('EELIGRUNS', str(int(r.eligible_runs)), '{}')
mac('ECONFPRIM', 100 * r.pooled, '{:.0f}')
mac('ECONFLO', 100 * r.lo, '{:.0f}')
mac('ECONFHI', 100 * r.hi, '{:.0f}')
mac('ECONFRUNW', 100 * r.run_mean, '{:.0f}')
mac('ECONFCROSS', 100 * r.confirmed, '{:.0f}')
mac('ECONFCROSSDIR', 100 * r.confirmed_dir, '{:.0f}')
mac('ECONFUNRES', 100 * r.unresolved_other, '{:.0f}')
mac('ECONFRUNS', str(int(P[(P.n == 20) & P.conflict].run.nunique())), '{}')
for n in (9, 20, 80):
    if n in S1.index:
        mac('ECONF' + W[n], 100 * S1.loc[n, 'pooled'], '{:.0f}')
F1 = pd.read_csv(os.path.join(SIG, 'e1_family.csv'))
f20 = F1[F1.n == 20]
mac('ECONFFAMS', str(int((f20.conflicts > 0).sum())), '{}')
mac('ECONFFAMN', str(len(f20)), '{}')

T2 = pd.read_csv(os.path.join(SIG, 'e2_tangent.csv'))
conf = T2[T2.group == 'confirmation']
for n in (20, 80):
    for d, dw in ((0.9, 'PNINE'), (0.7, 'PSEVEN'), (0.5, 'PFIVE')):
        g = conf[(conf.n == n) & (conf.delta == d)]
        if not len(g):
            continue
        g = g.iloc[0]; t = W[n] + dw
        mac('ETWOMOVE' + t, g.move_med, '{:.3f}')
        mac('ETWOTAN' + t, g['tangent|abs_err'], '{:.4f}')
        mac('ETWOZERO' + t, g['zeroth|abs_err'], '{:.4f}')
        mac('ETWOLIN' + t, g['endpoint interpolation|abs_err'], '{:.3f}')
        mac('ETWOPAIR' + t, g.paired_tangent_minus_zeroth_med, '{:+.4f}')
        mac('ETWOPAIRLO' + t, g.paired_lo, '{:+.4f}')
        mac('ETWOPAIRHI' + t, g.paired_hi, '{:+.4f}')
        mac('ETWOSIGN' + t, 100 * g['tangent|sign'] if np.isfinite(g['tangent|sign']) else 0, '{:.0f}')
        mac('ETWOCONTAIN' + t, 100 * g.contain, '{:.0f}')
        mac('ETWOCERT' + t, 100 * g.cert_le_p1, '{:.0f}')
        mac('ETWOCERTMED' + t, g.cert_med_finite, '{:.3f}')
        mac('ETWOCERTINF' + t, str(int(g.cert_infinite)), '{}')

E3 = pd.read_csv(os.path.join(SIG, 'e3_results.csv'))
p8 = E3[(E3.group == 'pooled') & (E3.epoch == 8)].set_index('model')
mac('EPMSEGAIN', '$%+.4f$ $[%+.4f,%+.4f]$' % (p8.loc['curve+tight', 'mse_gain'],
                                              p8.loc['curve+tight', 'mse_gain_lo'],
                                              p8.loc['curve+tight', 'mse_gain_hi']), '{}')
fam8 = E3[(E3.group != 'pooled') & (E3.epoch == 8) & E3.mse_gain.notna()]
mac('EPFAMEVAL', str(len(fam8)), '{}')
mac('EPFAMTOTAL', str(E3[E3.group != 'pooled'].group.nunique()), '{}')
mac('EPFAMIMPROVE', str(int((fam8.mse_gain > 0).sum())), '{}')
mac('EPFAMMACRO', fam8.mse_gain.mean(), '{:+.4f}')
na = E3[(E3.group != 'pooled') & (E3.epoch == 8) & (E3.status != 'ok')]
mac('EPFAMNOTEVAL', na.group.iloc[0].replace('_', '\\_') if len(na) else 'none', '{}')
mac('EPFAMNOTEVALWHY', re.sub(r'^not evaluable: ', '', na.status.iloc[0]) if len(na) else '', '{}')

Z = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(OUT, 'intr_[0-9]*.csv')))])
mac('IDBADPATH', 100 * Z.frac_invalid_old.mean(), '{:.1f}')
mac('IDBADPATHMAX', 100 * Z.frac_invalid_old.max(), '{:.0f}')
mac('IDBADNEG', 100 * Z.frac_negative_old.mean(), '{:.1f}')
rs = {c: [] for c in ('L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep')}
for (des, n), g in Z.groupby(['design', 'n']):
    h = g.groupby('model')[['L'] + list(rs)].mean()
    for c in rs:
        ok = (h[c] > 0) & (h['L'] > 0)
        if ok.sum() > 10:
            rs[c].append(np.corrcoef(np.log(h['L'][ok]), np.log(h[c][ok]))[0, 1])
mac('IDRSHUFMIN', float(np.min(rs['L_shuf'])), '{:.3f}')
mac('IDRSHUFMED', float(np.median(rs['L_shuf'])), '{:.3f}')
mac('IDRMEANMIN', float(np.min(rs['L_meanB'])), '{:.3f}')
mac('IDRMEANMED', float(np.median(rs['L_meanB'])), '{:.3f}')
TR = pd.read_csv(os.path.join(OUT, 'intr_train.csv'))
w = TR[TR.epoch.isin([48, 100])].pivot_table(index=['run', 'n'], columns='epoch',
                                             values=['L', 'L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep'])
dl = {c: -(np.log(w[(c, 100)]) - np.log(w[(c, 48)])) for c in ('L', 'L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep')}
for c, t in (('L_shuf', 'SHUF'), ('L_meanB', 'MEAN'), ('L_sep', 'SEP')):
    ok = np.isfinite(dl['L']) & np.isfinite(dl[c])
    mac('IDTRR' + t, float(np.corrcoef(dl['L'][ok], dl[c][ok])[0, 1]), '{:+.2f}')
ok = np.isfinite(dl['L']) & np.isfinite(dl['L_meanB_old'])
mac('IDTRRMEANOLD', float(np.corrcoef(dl['L'][ok], dl['L_meanB_old'][ok])[0, 1]), '{:+.2f}')
D = pd.DataFrame(dl).reset_index(); ranks = sorted(D.n.unique())
tr = {}
for c in ('L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep'):
    ex = one = 0
    for run, g in D.groupby('run'):
        g = g.sort_values('n')
        i0 = ranks.index(g.n.values[np.argmin(g['L'].values)])
        i1 = ranks.index(g.n.values[np.argmin(g[c].values)])
        ex += (i0 == i1); one += (abs(i0 - i1) <= 1)
    tr[c] = (ex, one)
mac('IDTRNRUNS', str(D.run.nunique()), '{}')
mac('IDTRTROUGHEX', str(tr['L_shuf'][0]), '{}')
mac('IDTRTROUGHONE', str(tr['L_shuf'][1]), '{}')
mac('IDTRTROUGHMEANEX', str(tr['L_meanB'][0]), '{}')
mac('IDTRTROUGHMEANONE', str(tr['L_meanB'][1]), '{}')

rp = os.path.join(OUT, 'rho.csv')
if os.path.exists(rp):
    R = pd.read_csv(rp)
    mac('RHOCELLS', f'{len(R):,}'.replace(',', '{,}'), '{}')
    mac('RHOALLVIOL', str(int((R.rho >= 1).sum())), '{}')
    mac('RHOHOLDS', str(int(R.holds.sum())) + ' of ' + f'{len(R):,}'.replace(',', '{,}'), '{}')
    mac('RHOMINUSMED', float(R.rho_minus.median()), '{:.2f}')
    mac('RHOPLUSMED', float(R.rho_plus.median()), '{:.2f}')
    mac('RHOGLOBALMED', float(R.rho.median()), '{:.2f}')
    wn = (R.hi - R.lo); wo = (R.hi_all - R.lo_all)
    mac('RHOWIDTHRATIO', float(wo[np.isfinite(wo)].median() / wn.median()), '{:.1f}')
    for n in (20, 80):
        mac('RHOREL' + W[n], float(R[R.n == n].rel.median()), '{:.2f}')

CP = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(root, 'continuation', 'continuation',
                                                                     'cpath_s*.csv')))
                if 'queries' not in f])
A = CP[(CP.bank == 'A') & (CP.method == 'real')].drop_duplicates(['model', 's'])
wv = A.pivot(index='model', columns='s', values='z_n80')
ov = ((wv[1.0] - wv[-1.0]) / 2).dropna()
sdz = float(wv[1.0].reindex(ov.index).std())
fmap = pd.read_csv(os.path.join(root, 'continuation', 'continuation', 'family_map.csv'))\
    .drop_duplicates('model').set_index('model')
gg = pd.DataFrame({'o': ov, 'lin': fmap.fam_broad.reindex(ov.index)}).dropna()
per_lin = gg.groupby('lin').o.apply(lambda x: float(np.sqrt((x ** 2).mean())))
mac('CTFLOORFOURMLIN', 100 * float(per_lin.mean()) / sdz, '{:.0f}')
mac('CTFLOORFOURMMED', 100 * float(ov.abs().median()) / sdz, '{:.0f}')
mac('CTFLOORLINEAGES', str(int(gg.lin.nunique())), '{}')

bp = os.path.join(SIG, 'e4_bridge.csv')
if os.path.exists(bp):
    B = pd.read_csv(bp).set_index(['src', 'cohort'])
    for src, s in (('train', 'TRAIN'), ('val', 'VAL')):
        for coh, c in (('original14', 'FOURTEEN'), ('thirteen', 'THIRTEEN'), ('all_tv', 'ALL')):
            if (src, coh) in B.index:
                x = B.loc[(src, coh)]
                mac('BRIDGE' + s + c + 'N', str(int(x.N)), '{}')
                for col, t in (('n1', 'ONE'), ('n10', 'TEN'), ('n80', 'EIGHTY'), ('twonn_fit', 'TWONN')):
                    mac('BRIDGE' + s + c + t, float(x[col]), '{:+.2f}')
                mac('BRIDGE' + s + c + 'TWONNTHREE', float(x['twonn_fit']), '{:+.3f}')

sp = os.path.join(SIG, 'e6_summary.csv')
if os.path.exists(sp):
    S6 = pd.read_csv(sp); g20 = S6[S6.n == 20].sort_values('setting').reset_index(drop=True)
    NICE = {'cifar100_resnet34': 'ResNet-34 on CIFAR-100', 'cifar10_wrn16_4': 'WRN-16-4 on CIFAR-10'}
    for i, t in enumerate(('A', 'B')):
        if i < len(g20):
            x = g20.iloc[i]
            mac('ESIXSETTING' + t, NICE.get(x.setting, x.setting.replace('_', '\\_')), '{}')
            mac('ESIXRUNS' + t, str(int(x.runs)), '{}')
            mac('ESIXELIG' + t, str(int(x.eligible)), '{}')
            mac('ESIXCONF' + t, 100 * x.pooled, '{:.0f}')
            mac('ESIXCONFLO' + t, 100 * x.lo, '{:.0f}')
            mac('ESIXCONFHI' + t, 100 * x.hi, '{:.0f}')
            mac('ESIXRUNW' + t, 100 * x.run_weighted, '{:.0f}')
            mac('ESIXRUNSHIT' + t, str(int(x.runs_with_conflict)), '{}')
            mac('ESIXCROSS' + t, 100 * x.cross_bank, '{:.0f}')
    mac('ESIXSEEDS', str(int(g20.runs.max())), '{}')

cp = os.path.join(SIG, 'e7_contrast.csv')
if os.path.exists(cp):
    C7 = pd.read_csv(cp)
    PK = {'documented recipe (aug)': 'AUG', 'no augmentation (declared extension)': 'NOAUG'}
    for pkg, pt in PK.items():
        for st, stt in (('cifar100_resnet18', 'RES'), ('cifar100_vgg11', 'VGG')):
            g = C7[(C7.n == 20) & (C7.package == pkg) & (C7.setting == st)]
            if not len(g):
                continue
            x = g.iloc[0]
            for k, v, f in (('TRUE', x.true, '{:+.3f}'), ('RAND', x['rand'], '{:+.3f}'),
                            ('DIFF', x.contrast, '{:+.3f}'), ('LO', x.lo, '{:+.3f}'),
                            ('HI', x.hi, '{:+.3f}')):
                mac('ESEVEN' + pt + stt + k, float(v), f)
            mac('ESEVEN' + pt + stt + 'SEEDS',
                str(int(x.seeds_same_sign)) + ' of ' + str(int(x.seeds)), '{}')
    FT = pd.read_csv(os.path.join(SIG, 'e7_fit.csv'))
    for pkg, pt in PK.items():
        for arch, at in (('resnet18', 'RES'), ('vgg11', 'VGG')):
            for lb, lt in (('true', 'TRUE'), ('rand', 'RAND')):
                g = FT[(FT.package == pkg) & (FT.arch == arch) & (FT.labels == lb)]
                if len(g):
                    mac('ESEVENFIT' + pt + at + lt, 100 * float(g.train_acc.iloc[0]), '{:.0f}')
    MT = pd.read_csv(os.path.join(SIG, 'e7_matched.csv'))
    mm = MT[(MT.aug == 0) & (MT.target == 0.99)].iloc[0]
    mac('ESEVENMATCHTRUE', float(mm.o_true), '{:+.3f}')
    mac('ESEVENMATCHRAND', float(mm.o_rand), '{:+.3f}')
    mac('ESEVENMATCHDIFF', float(mm['diff']), '{:+.3f}')
    verdict = (
        'Over the fixed early window at $n=m$ the odd part moves about twice as far under semantic '
        'labels ($' + BS + 'ESEVENNOAUGRESTRUE$ against $' + BS + 'ESEVENNOAUGRESRAND$ without '
        'augmentation, contrast $' + BS + 'ESEVENNOAUGRESDIFF$ $[' + BS + 'ESEVENNOAUGRESLO,'
        + BS + 'ESEVENNOAUGRESHI]$, every seed agreeing), and the gap survives matching the arms at '
        'equal attained training accuracy ($' + BS + 'ESEVENMATCHTRUE$ against $' + BS
        + 'ESEVENMATCHRAND$ at $99' + BS + '%$, the random arm having memorised).  It is a '
        'difference of degree --- memorisation drives the odd part outside the null too --- and the '
        'VGG-11-BN arm never fitted the permutation')
    mac('ESEVENVERDICT', verdict, '{}')

with open(os.path.join(root, 'reversal_numbers.tex'), 'w') as f:
    f.write(base + '\n% ---- additions (reversal_tests/manifest_reversal.py) ----\n')
    for k, v in out.items():
        f.write('\\newcommand{\\%s}{%s}\n' % (k, v))
    f.write('% ---- corrections to earlier values ----\n')
    for k, v in over.items():
        f.write('\\renewcommand{\\%s}{%s}\n' % (k, v))
names = re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', open(os.path.join(root, 'reversal_numbers.tex')).read())
assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1][:5]
print('reversal_numbers.tex:', len(names), 'macros;', len(out), 'new,', len(over), 'overridden')
print('overridden:', sorted(over))

defined = set(names) | set(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}',
                                      open(os.path.join(root, 'main_numbers.tex')).read()))
used = set()
missing = sorted(used - defined - {'TwoNN', 'GRIDE'})
if missing:
    with open(os.path.join(root, 'reversal_numbers.tex'), 'a') as f:
        f.write('% ---- PENDING: no analysis has produced these yet ----\n')
        for k in missing:
            f.write('\\newcommand{\\%s}{\\textbf{??}}\n' % k)
    print('PENDING placeholders written for', len(missing), 'macros:', missing)
''',
# ---------------------------------------------------------------- results/continuation/continuation/summarize.py
'results/continuation/continuation/summarize.py': r'''import pandas as pd, numpy as np, json, glob
M={}
def add(k,v,fmt='{:.3f}'): M[k]=fmt.format(v) if isinstance(v,(int,float,np.floating)) else str(v)
rep=pd.read_csv('replication_check.csv').set_index(['cohort','n'])
add('CTDEVPCTFOURM',rep.loc[('dev24',80),'med_abs_pct_dim_change'],'{:.0f}'); add('CTCONFPCTFOURM',rep.loc[('np55',80),'med_abs_pct_dim_change'],'{:.1f}')
add('CTDEVPCTHALFM',rep.loc[('dev24',10),'med_abs_pct_dim_change'],'{:.0f}'); add('CTCONFPCTHALFM',rep.loc[('np55',10),'med_abs_pct_dim_change'],'{:.0f}')
br=pd.read_csv('c1_by_rank.csv'); s=json.load(open('c1_summary.json')); add('CTNNETS',s['n_models'],'{:d}')
for bank in 'AB':
    x=br[(br.bank==bank)&(br.cohort=='all')].set_index('n')
    add(f'CTCE{bank}FOURM',x.loc[80,'med_ce']); add(f'CTCE{bank}NEGFRAC',100*(1-x.loc[80,'frac_ce_pos']),'{:.0f}'); add(f'CTABSO{bank}FOURM',x.loc[80,'med_abs_o']); add(f'CTCE{bank}NINE',x.loc[9,'med_ce']); add(f'CTCT{bank}FOURM',x.loc[80,'med_ct'])
    f=s['family'][f'{bank}_n80']; add(f'CTFAM{bank}MEAN',f['equal_family_mean']); add(f'CTFAM{bank}LO',f['lo']); add(f'CTFAM{bank}HI',f['hi'])
    n=s['nulls'][f'n80_bank{bank}']; add(f'CTNULLGCE{bank}',n['gauss']['null_med_abs_ce']); add(f'CTNULLSCE{bank}',n['sign']['null_med_abs_ce']); add(f'CTNULLGO{bank}',n['gauss']['null_med_abs_o']); add(f'CTREALNULLR{bank}',n['gauss']['r_real_null_ce'],'{:.2f}')
add('CTRCEAB',s['reliability']['n80']['r_ce_AB'],'{:.2f}'); add('CTSIGNAB',100*s['reliability']['n80']['sign_agree_ce'],'{:.0f}'); add('CTDIMRATIOA',np.exp(-br[(br.bank=='A')&(br.cohort=='all')].set_index('n').loc[80,'med_ct']),'{:.2f}')
sc=pd.read_csv('c1_scurve_bankA.csv',index_col=0); fl=pd.read_csv('c1_identification_floor.csv').set_index('n'); add('CTFLOORFOURM',100*fl.loc[80,'floor_over_sd'],'{:.0f}'); add('CTFLOORNINE',100*fl.loc[9,'floor_over_sd'],'{:.0f}')
try:
    c2=json.load(open('c2_summary.json')); g=c2['gate']; add('CTCTWONMODELS',c2['n_models'],'{:d}'); add('CTCTWOVALID',100*g['valid'],'{:.0f}'); add('CTCTWOMEDERR',g['med_abs_err'],'{:.4f}'); add('CTCTWOPNINETY',g['p90_abs_err'],'{:.4f}')
    add('CTCTWOLOSSRATIO',g['loss_ratio'],'{:.2f}'); add('CTCTWOCERT',100*g['certrad_le_p1_frac'],'{:.0f}'); add('CTCTWOCONTAIN',100*g['containment'],'{:.0f}'); add('CTSLOPEZERO',c2['slopes']['zeroth'],'{:.2f}'); add('CTSLOPEONE',c2['slopes']['tangent'],'{:.2f}')
    E=pd.read_csv('c2_cells.csv'); conf=E[E.cohort!='dev24'] if (E.cohort!='dev24').any() else E
    for dl,tag in ((.03,'PTHREE'),(.1,'PONE'),(.2,'PTWO'),(.3,'PTHR')):
        x=conf[(conf.eps==1)&(conf.delta==dl)&(conf.n==80)]; add(f'CTERRT{tag}',x.err_tangent.abs().median(),'{:.4f}'); add(f'CTERRF{tag}',x.err_frozen.abs().median(),'{:.4f}'); add(f'CTCERT{tag}',100*(x.certrad<=.1).mean(),'{:.0f}')
except FileNotFoundError: pass
for bank,fc in (('A','fam_broad'),('B','fam_broad'),('A','fam_prefix')):
    c=pd.read_csv(f'c3_comparisons_bank{bank}_{fc}.csv').set_index(['base','cand']); tag=bank+('P' if fc=='fam_prefix' else '')
    for (b,cn),nm in ((('B0','R+'),'RPLUS'),(('B1','I+'),'IPLUS'),(('B2','C'),'C'),(('B1','Ieo'),'IEO'),(('B3','B3+all'),'BTHREE')):
        r=c.loc[(b,cn)]; add(f'CT{nm}{tag}REL',100*r.relMSE,'{:.0f}'); add(f'CT{nm}{tag}RELLO',100*r.relMSE_lo,'{:.0f}'); add(f'CT{nm}{tag}RELHI',100*r.relMSE_hi,'{:.0f}'); add(f'CT{nm}{tag}DR',r.dR2,'{:+.3f}'); add(f'CT{nm}{tag}DRLO',r.dR2_lo,'{:+.3f}'); add(f'CT{nm}{tag}DRHI',r.dR2_hi,'{:+.3f}')
T=pd.read_csv('null199_summary.csv')
for n in (10,80):
    for term in ('ce','o'):
        x=T[(T.n==n)&(T.null=='gauss')&(T.term==term)]; add(f'CTNULLSIG{term.upper()}{n}',int((x.p_abs<=.05).sum()),'{:d}'); add(f'CTNULLZ{term.upper()}{n}',float(np.median(np.abs(x.z))),'{:.1f}')
L=pd.read_csv('logit_tv8.csv'); add('CTLOGITN',L.model.nunique(),'{:d}'); add('CTLOGITABSTEN',float(L[L.n==10].dlogL_nullrefl.abs().median()),'{:.3f}'); add('CTLOGITABSFOURM',float(L[L.n==80].dlogL_nullrefl.abs().median()),'{:.3f}'); add('CTLOGITMAX',float(L.dlogL_nullrefl.abs().max()),'{:.2f}'); add('CTLOGITNZERO',int((L.groupby('model').null_energy_share.first()<0.01).sum()),'{:d}')
X=pd.concat([pd.read_csv(f) for f in glob.glob('pextra_*.csv')]).drop_duplicates(); xb=X[(X.exp=='X')]; add('CTSLOPEBAND',float(xb[xb.regime=='band_zeta0'].slope_small_eps.median()),'{:.2f}'); add('CTSLOPEFIXED',float(xb[xb.regime=='fixed_s1'].slope_small_eps.median()),'{:.2f}'); rr=X[X.exp=='R']; add('CTEPSADM',float(rr.eps_admissible.median()),'{:.2f}'); dd=X[(X.exp=='D')&(X.s0==1)&(X.h==-.25)]; add('CTDERIVERRTEN',float(dd[dd.n==10].logerr_lin.abs().median()),'{:.3f}'); add('CTDERIVERRFOURM',float(dd[dd.n==80].logerr_lin.abs().median()),'{:.3f}')
sA=pd.read_csv('c3_scores_bankA_fam_broad.csv',index_col=0); add('CTRSQBTWO',sA.loc['B2','R2']); add('CTRSQC',sA.loc['C','R2']); add('CTRSQIEO',sA.loc['Ieo','R2']); add('CTRSQBZERO',sA.loc['B0','R2']); add('CTNFAMBROAD',24,'{:d}'); add('CTNFAMPREFIX',78,'{:d}')
open('continuation_macros.tex','w').write(''.join(f'\\newcommand{{\\{k}}}{{{v}}}\n' for k,v in M.items())); print(len(M),'macros written'); print(open('continuation_macros.tex').read()[:1500])
''',
# ---------------------------------------------------------------- results/gap_null/gapnull.py
'results/gap_null/gapnull.py': r'''import numpy as np, pandas as pd
from scipy.special import digamma
K, m, n = 100, 20, 80; q1 = int(np.ceil((n - m + 1) / m)); q2 = int(np.ceil((2 * n - m + 1) / m)); kap = digamma(2 * n) - digamma(n)
rng = np.random.default_rng(80)
def stats(M):
    D = np.sqrt(((M[:, None, :] - M[None, :, :]) ** 2).sum(-1)); D[np.arange(K), np.arange(K)] = np.nan
    Dbar = np.nanmean(D, 1); dl = D / Dbar[:, None] - 1; s = np.sort(np.where(np.isnan(dl), np.inf, dl), 1)
    G = np.mean(s[:, q2 - 1] - s[:, q1 - 1]); Ds = np.sort(np.where(np.isnan(D), np.inf, D), 1)
    L0 = np.mean(np.log(Ds[:, q2 - 1] / Ds[:, q1 - 1])); cv = np.mean(np.nanstd(D, 1) / Dbar)
    return np.log(kap / L0), np.log(G), cv
rows = []
for fam in ('gauss', 'gausslow', 'unif', 'simplex'):
    for rep in range(60):
        Dm = int(rng.integers(64, 2048)) if fam != 'gausslow' else int(rng.integers(12, 60))
        if fam in ('gauss', 'gausslow'): M = rng.standard_normal((K, Dm))
        elif fam == 'unif': M = rng.uniform(-1, 1, (K, Dm))
        else:
            E = np.eye(K); E -= E.mean(0); amp = 10 ** rng.uniform(-1.7, -0.2); M = E * 10 / np.sqrt(2) + amp * 10 * rng.standard_normal((K, K)) / np.sqrt(2)
        z, g, cv = stats(M); rows.append(dict(family=fam, rep=rep, D=Dm, log_dcen=z, log_G=g, cv=cv))
T = pd.DataFrame(rows); T.to_csv('gapnull.csv', index=False)
for fam, g in T.groupby('family'):
    b = np.polyfit(g.log_G, g.log_dcen, 1)[0]; r = np.corrcoef(g.log_G, g.log_dcen)[0, 1]
    print(f'{fam:8s} r={r:+.4f} slope={b:+.3f} cv range {g.cv.min():.3f}-{g.cv.max():.3f}')
''',
# ---------------------------------------------------------------- results/verification/manifest_verification.py
'results/verification/manifest_verification.py': r'''import glob, os, re, subprocess
import numpy as np, pandas as pd

here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
OUT, SIG = os.path.join(here, 'out'), os.path.join(here, 'sig')
subprocess.run(['python', 'manifest_significance_summary.py'], cwd=os.path.join(root, 'significance_summary'), check=True,
               capture_output=True)
base = open(os.path.join(root, 'significance_summary_numbers.tex')).read().rstrip()
existing = set(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', base))
out, over = {}, {}

def mac(name, val, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', name), name
    v = val if isinstance(val, str) else fmt.format(val)
    (over if name in existing else out)[name] = v

BS = chr(92)
W = {9: 'NINE', 10: 'TEN', 20: 'TWENTY', 40: 'FORTY', 80: 'EIGHTY'}
DW = {0.95: 'PNINEFIVE', 0.9: 'PNINE', 0.8: 'PEIGHT', 0.7: 'PSEVEN', 0.5: 'PFIVE'}

P = pd.read_csv(os.path.join(SIG, 'e1_pairs.csv'))
S1 = pd.read_csv(os.path.join(SIG, 'e1_summary.csv')).set_index('n')
mac('ERUNS', str(P.run.nunique()), '{}')
mac('ELEVELS', str(int(P.groupby('run').e1.nunique().sum() + P.run.nunique())), '{}')
mac('ECPAIRS', str(int(len(P[P.n == 20]))), '{}')
r = S1.loc[20]
mac('EELIG', str(int(r.eligible)), '{}')
mac('EELIGRUNS', str(int(r.eligible_runs)), '{}')
mac('ECONFPRIM', 100 * r.pooled, '{:.0f}')
mac('ECONFLO', 100 * r.lo, '{:.0f}')
mac('ECONFHI', 100 * r.hi, '{:.0f}')
mac('ECONFRUNW', 100 * r.run_mean, '{:.0f}')
mac('ECONFCROSS', 100 * r.confirmed, '{:.0f}')
mac('ECONFCROSSDIR', 100 * r.confirmed_dir, '{:.0f}')
mac('ECONFUNRES', 100 * r.unresolved_other, '{:.0f}')
mac('ECONFRUNS', str(int(P[(P.n == 20) & P.conflict].run.nunique())), '{}')
mac('ECONFCOUNT', str(int(r.conflicts)), '{}')
mac('ECONFELIG', str(int(r.eligible)), '{}')
mac('ECONFUNCOND', 100 * r.conflicts / int(len(P[P.n == 20])), '{:.0f}')
mac('ESTABLEN', str(int(r.stable_full_n)), '{}')
mac('EDISJN', str(int(r.early_disjunctive_n)), '{}')
for n in (9, 20, 80):
    if n in S1.index:
        mac('ECONF' + W[n], 100 * S1.loc[n, 'pooled'], '{:.0f}')

        mac('ECONFN' + W[n], str(int(S1.loc[n, 'conflicts'])), '{}')
        mac('ECONFD' + W[n], str(int(S1.loc[n, 'eligible'])), '{}')
F1 = pd.read_csv(os.path.join(SIG, 'e1_family.csv'))
f20 = F1[F1.n == 20]
mac('ECONFFAMS', str(int((f20.conflicts > 0).sum())), '{}')
mac('ECONFFAMN', str(len(f20)), '{}')

c4 = os.path.join(root, 'continuation', 'continuation', 'round2', 'c4_all.csv')
if os.path.exists(c4):
    C4 = pd.read_csv(c4)
    mac('CFNETS', str(int(C4.model.nunique())), '{}')
    mac('CFDMIN', str(int(C4.D.min())), '{}')
    mac('CFLOGITERR', '%.0e' % float(max(C4.logit_err_N.max(), C4.logit_err_T.max())), '{}')
    mac('CFTVSN', '%.0e' % float(C4.dist_T_vs_N_maxrel.max()), '{}')
    for n, t in ((10, 'TEN'), (20, 'TWENTY'), (80, 'EIGHTY')):
        g = C4[C4.n == n]
        if not len(g):
            continue
        z = -g.dlogL_nullrefl
        mac('CFZMED' + t, float(z.median()), '{:+.3f}')
        mac('CFZABS' + t, float(z.abs().median()), '{:.3f}')
        mac('CFZSAME' + t, 100 * float(max((z > 0).mean(), (z < 0).mean())), '{:.0f}')
        mac('CFZOVER' + t, 100 * float((z.abs() > .05).mean()), '{:.0f}')
        mac('CFZQLO' + t, float(z.quantile(.25)), '{:+.3f}')
        mac('CFZQHI' + t, float(z.quantile(.75)), '{:+.3f}')

import glob as _g2
_cen = _g2.glob(os.path.join(root, 'imagenet', 'mech', 'cen_*.csv'))
if _cen:
    _C = pd.concat([pd.read_csv(f) for f in _cen])
    _C = _C.groupby(['model', 'n']).agg(dhat0=('dhat0', 'mean')).reset_index()
    _nc = pd.read_csv(os.path.join(root, 'imagenet', 'centroid_dist_cv_val.csv'))\
        .drop_duplicates('model').set_index('model')
    _g = _C[(_C.n == 80) & _C.dhat0.notna()].set_index('model').join(_nc[['NC2_equiangular']], how='inner')
    _gs = pd.read_csv(os.path.join(root, 'imagenet', 'sweeps', 'gap_statistic', 'gapstat_0_222.csv'))
    _gs = _gs[_gs.n == 80].groupby('model')[['cent_cv']].mean()
    _g = _g.join(_gs, how='inner').dropna()
    _z, _q, _cv = np.log(_g.dhat0), np.log(_g.NC2_equiangular), np.log(_g.cent_cv)
    _ra = _z - np.polyval(np.polyfit(_cv, _z, 1), _cv)
    _rb = _q - np.polyval(np.polyfit(_cv, _q, 1), _cv)
    mac('RNCPARTIAL', float(np.corrcoef(_ra, _rb)[0, 1]), '{:+.3f}')

_nn = os.path.join(SIG, 'nc2null_summary.csv')
if os.path.exists(_nn):
    _N = pd.read_csv(_nn).set_index('family')
    _fam = ['gauss', 'gausslow', 'unif', 'simplex']
    _f = _N.loc[_fam]
    mac('NCNULLREPS', str(int(_N.loc['all four', 'reps'])), '{}')
    mac('NCNULLFAMREPS', str(int(_f.reps.iloc[0])), '{}')
    mac('NCNULLRAWLO', float(_f.r_raw_NC2.max()), '{:+.3f}')
    mac('NCNULLRAWHI', float(_f.r_raw_NC2.min()), '{:+.3f}')
    mac('GNULLRAWWEAKEST', float(_f.r_raw_G.max()), '{:+.3f}')
    mac('NCNULLPARTLO', float(_f.r_partial_NC2.max()), '{:+.2f}')
    mac('NCNULLPARTHI', float(_f.r_partial_NC2.min()), '{:+.2f}')
    mac('NCNULLPARTPOOL', float(_N.loc['all four', 'r_partial_NC2']), '{:+.2f}')
    for _k, _t in (('gauss', 'GAUSS'), ('gausslow', 'GAUSSLOW'), ('unif', 'UNIF'), ('simplex', 'SIMPLEX')):
        mac('NCNULLPART' + _t, float(_N.loc[_k, 'r_partial_NC2']), '{:+.2f}')
        mac('NCNULLRAW' + _t, float(_N.loc[_k, 'r_raw_NC2']), '{:+.2f}')
        mac('GNULLPART' + _t, float(_N.loc[_k, 'r_partial_G']), '{:+.2f}')
        mac('GNULLRAW' + _t, float(_N.loc[_k, 'r_raw_G']), '{:+.3f}')
    mac('GNULLPARTPOOL', float(_N.loc['all four', 'r_partial_G']), '{:+.2f}')
    mac('GNULLPARTLO', float(_f.r_partial_G.max()), '{:+.2f}')
    mac('GNULLPARTHI', float(_f.r_partial_G.min()), '{:+.2f}')
    mac('NCNULLCVLO', float(_N.loc['all four', 'cv_lo']), '{:.3f}')
    mac('NCNULLCVHI', float(_N.loc['all four', 'cv_hi']), '{:.3f}')
    _rcv = pd.read_csv(os.path.join(root, 'imagenet', 'sweeps', 'gap_statistic', 'gapstat_0_222.csv'))
    _rcv = _rcv[_rcv.n == 80].groupby('model').cent_cv.mean()
    mac('NETCVLO', float(_rcv.min()), '{:.3f}')
    mac('NETCVHI', float(_rcv.max()), '{:.3f}')

_cn = os.path.join(SIG, 'e1_null.csv')
if os.path.exists(_cn):
    _CN = pd.read_csv(_cn).set_index('n')
    for _n, _t in ((20, 'TWENTY'), (80, 'EIGHTY')):
        if _n in _CN.index:
            _r = _CN.loc[_n]
            mac('CNSHUFG' + _t, 100 * float(_r['null_global']), '{:.0f}')
            mac('CNSHUFGLO' + _t, 100 * float(_r['null_global_lo']), '{:.0f}')
            mac('CNSHUFGHI' + _t, 100 * float(_r['null_global_hi']), '{:.0f}')
            mac('CNSHUFR' + _t, 100 * float(_r['null_within run']), '{:.0f}')
            mac('CNSHUFF' + _t, 100 * float(_r['null_within family x epoch pair']), '{:.0f}')
            mac('CNOBS' + _t, 100 * float(_r['observed']), '{:.0f}')
            mac('CNCLOSED' + _t, 100 * float(_r['closed_form']), '{:.0f}')
            mac('CNSDCOMP' + _t, float(_r['sd_component']), '{:.3f}')
            mac('CNSDRES' + _t, float(_r['sd_residual_term']), '{:.3f}')
            mac('CNP' + _t, float(_r['p_within run']), '{:.3f}')
_nn2 = os.path.join(SIG, 'e1_noisenull.csv')
if os.path.exists(_nn2):
    _NN = pd.read_csv(_nn2).set_index('n')
    for _n, _t in ((20, 'TWENTY'), (80, 'EIGHTY')):
        if _n in _NN.index:
            _r = _NN.loc[_n]
            mac('CNNOISEALL' + _t, 100 * float(_r['conflict_rate_of_all']), '{:.1f}')
            mac('CNNOISEELIG' + _t, 100 * float(_r['conflict_rate_given_eligible']), '{:.0f}')
            mac('CNNOISEFRAC' + _t, 100 * float(_r['frac_eligible']), '{:.0f}')
            mac('CNNOISECKPT' + _t, str(int(_r['checkpoints'])), '{}')

ep = os.path.join(SIG, 'e1_pilot.csv')
if os.path.exists(ep):
    P1 = pd.read_csv(ep)
    for n, t in ((20, 'TWENTY'), (80, 'EIGHTY')):
        for arm, at in (('free', 'FREE'), ('span', 'SPAN'), ('random', 'RAND')):
            g = P1[(P1.n == n) & (P1.arm == arm)]
            if len(g):
                g = g.iloc[0]
                mac('PILOTA' + at + t, float(g.A), '{:.3f}')
                mac('PILOTB' + at + t, float(g.B), '{:.4f}')
                mac('PILOTTR' + at + t, 100 * float(g.transfer), '{:.0f}')
    mac('PILOTMODELS', str(int(P1.models.max())), '{}')

qp = os.path.join(SIG, 'e2_commonQ.csv')
if os.path.exists(qp):
    Q2 = pd.read_csv(qp)
    for bank in ('A', 'B'):
        for n, t in ((20, 'TWENTY'), (80, 'EIGHTY')):
            g = Q2[(Q2.bank == bank) & (Q2.n == n)]
            if not len(g):
                continue
            g = g.iloc[0]
            mac('QLEVEL' + bank + t, float(g.level_med), '{:.3f}')
            mac('QLEVELPNINETY' + bank + t, float(g.level_p90), '{:.3f}')
            mac('QDIFF' + bank + t, float(g.diff_med), '{:.3f}')
            mac('QCANCEL' + bank + t, 100 * float(g.cancellation), '{:.0f}')
            mac('QSURV' + bank + t, 100 * float(g.survives), '{:.0f}')
            mac('QDZ' + bank + t, float(g.dz_med), '{:.3f}')
            mac('QFLIPS' + bank + t, str(int(g.flips)), '{}')
            mac('QRUNS' + bank + t, str(int(g.runs)), '{}')
            mac('QSAME' + bank + t, 100 * float(g.level_same_sign) / 100, '{:.0f}')
    mac('QINVLOGIT', '%.0e' % float(Q2.logit_err_max.max()), '{}')
    mac('QINVMEAN', '%.0e' % float(Q2.mean_err_max.max()), '{}')
    mac('QINVWITHIN', '%.0e' % float(Q2.within_err_max.max()), '{}')

import glob as _g4
_q2f = _g4.glob(os.path.join(root, 'verification', 'out_b', 'e2q_*.csv'))
if _q2f:
    _Q2 = pd.concat([pd.read_csv(f) for f in _q2f], ignore_index=True)
    _Q2 = _Q2[_Q2.status == 'ok']
    mac('QRSETTINGS', str(int(_Q2.run.str.replace(r'_s\d+$', '', regex=True).nunique())), '{}')
    mac('QRDATASETS', ', '.join(sorted(_Q2.dataset.unique())), '{}')
    mac('QRFEATDIM', str(int(_Q2.D.iloc[0])), '{}')
    mac('QRNULLLO', str(int(_Q2.null_dim.min())), '{}')
    mac('QRNULLHI', str(int(_Q2.null_dim.max())), '{}')
    mac('QRHEADLO', str(int(_Q2.head_rank.min())), '{}')
    mac('QRHEADHI', str(int(_Q2.head_rank.max())), '{}')
    mac('QRLOGITERR', '%.0e' % float(_Q2[['logit_err_t0', 'logit_err_t1']].max().max()), '{}')
    mac('QRMEANERR', '%.0e' % float(_Q2[['mean_err_t0', 'mean_err_t1']].max().max()), '{}')
    mac('QRWITHINERR', '%.0e' % float(_Q2[['within_err_t0', 'within_err_t1']].max().max()), '{}')

_pr = os.path.join(root, 'verification', 'out_b', 'pilot_span.csv')
if os.path.exists(_pr):
    _PR = pd.read_csv(_pr)
    mac('PILOTMODELSN', str(int(_PR.model.nunique())), '{}')
    mac('PILOTTHETA', float(_PR.theta.iloc[0]), '{:.1f}')
    mac('PILOTRANK', str(int(_PR['rank'].iloc[0])), '{}')
    mac('PILOTSTEPS', str(int(_PR.steps.iloc[0])), '{}')
    mac('PILOTDMIN', str(int(_PR.D.min())), '{}')
    mac('PILOTDMAX', str(int(_PR.D.max())), '{}')
    for _n, _t in ((20, 'TWENTY'), (80, 'EIGHTY')):
        _g = _PR[_PR.n == _n]
        if not len(_g):
            continue
        for _a, _b, _lab in (('TA_opt', 'TB_opt', 'FREE'), ('TA_span', 'TB_span', 'SPAN'),
                             ('TA_rand', 'TB_rand', 'RAND')):
            _A, _B = _g[_a].abs(), _g[_b].abs()
            mac('PR' + _lab + 'A' + _t, float(_A.median()), '{:.3f}')
            mac('PR' + _lab + 'B' + _t, float(_B.median()), '{:.4f}')
            mac('PR' + _lab + 'RATMED' + _t, 100 * float(_B.median() / _A.median()), '{:.0f}')
            mac('PR' + _lab + 'MEDRAT' + _t, 100 * float((_B / _A).median()), '{:.0f}')
            mac('PR' + _lab + 'SIGN' + _t, 100 * float((np.sign(_g[_a]) == np.sign(_g[_b])).mean()), '{:.0f}')

_cr = os.path.join(SIG, 'cohort_rows.csv')
if os.path.exists(_cr):
    _CR = pd.read_csv(_cr).set_index('analysis_row')
    for _k, _t in (('K50_m20_n20', 'KFIFTY'), ('strat_K100_m20_n20', 'KHUNDRED')):
        if _k in _CR.index:
            _r = _CR.loc[_k]
            mac('CR' + _t + 'R', float(_r.r), '{:+.3f}')
            mac('CR' + _t + 'RDRAW', float(_r.r_mean_per_draw), '{:+.3f}')
            mac('CR' + _t + 'N', str(int(_r.model_count)), '{}')
            mac('CR' + _t + 'MAIN', float(_r.r_main), '{:+.3f}')
            mac('CR' + _t + 'NP', float(_r.r_NP), '{:+.3f}')
            mac('CR' + _t + 'FAM', float(_r.r_FAM), '{:+.3f}')

    _cenf = _g2.glob(os.path.join(root, 'imagenet', 'mech', 'cen_*.csv'))
    if _cenf:
        _CC = pd.concat([pd.read_csv(f) for f in _cenf])
        _CC = _CC[_CC.n == 20].groupby('model').dhat.mean()
        _e5 = pd.read_csv(os.path.join(root, 'imagenet', 'err5_all.csv'))\
            .drop_duplicates('model').set_index('model').err5
        _zz = np.log(_CC); _yy = np.log(_zz.index.map(_e5))
        _o = np.isfinite(_zz) & np.isfinite(_yy)
        mac('CRCENR', float(np.corrcoef(_zz[_o], _yy[_o])[0, 1]), '{:+.3f}')
        mac('CRCENN', str(int(_o.sum())), '{}')
        mac('CRCENDRAWS', str(int(pd.concat([pd.read_csv(f) for f in _cenf]).draw.nunique())), '{}')
    mac('CRAGGMAX', float((_CR.r - _CR.r_mean_per_draw).abs().max()), '{:.3f}')

import glob as _g5
_rf = _g5.glob(os.path.join(root, 'readouts', 'followup', 'refl_dev_*.csv'))\
    + _g5.glob(os.path.join(root, 'readouts', 'followup', 'refl_np_*.csv'))
if _rf:
    _RF = pd.concat([pd.read_csv(f) for f in _rf])
    _h = _RF[(_RF.m == 20) & (_RF.n == 80)]
    for _pop, _tg in (('main', 'DEV'), ('NP', 'CONF')):
        _x = _h[_h['pop'] == _pop]
        if not len(_x):
            continue
        _le = np.log(_x.err5.values)
        from scipy.special import digamma as _dg
        _z = np.log(_dg(160) - _dg(80)) - _x.logL.values
        _dz = -_x.dlogL_reflect.values
        mac('RFZERR' + _tg, float(np.corrcoef(_dz, _le)[0, 1]), '{:+.2f}')
        mac('RFZCORRORIG' + _tg, float(np.corrcoef(_z, _le)[0, 1]), '{:+.2f}')
        mac('RFZCORRREFL' + _tg, float(np.corrcoef(_z + _dz, _le)[0, 1]), '{:+.2f}')
        mac('RFZN' + _tg, str(int(len(_x))), '{}')

_rac = os.path.join(SIG, 'routeA_curve.csv')
_ras = os.path.join(SIG, 'routeA_sensitivity.csv')
if os.path.exists(_rac) and os.path.exists(_ras):
    _C = pd.read_csv(_rac)
    _S = pd.read_csv(_ras)
    _TAG = {'T_two_bank': 'T', 'S_single_bank': 'S', 'M_magnitude_both': 'M', 'U_interval': 'U'}
    mac('RAPAIRS', str(int(_C[_C.n == 20].pairs.iloc[0])), '{}')

    mac('RASCORETWENTY', str(int(_S[(_S.n == 20) & (_S.reference == 'H_pooled')].scored.max())), '{}')
    mac('RASCOVTWENTY', 100 * float(_S[(_S.n == 20) & (_S.rule == 'S_single_bank')].coverage.max()), '{:.0f}')

    _TGT = 0.25
    mac('RACOV', 100 * _TGT, '{:.0f}')
    for _ref, _rt in (('H_pooled', 'POOL'), ('H_split', 'SPLIT'), ('H1_only', 'ONE')):
        for _r, _t in _TAG.items():
            _g = _S[(_S.n == 80) & (_S.reference == _ref) & (_S.rule == _r)].copy()
            _g['d'] = (_g.coverage - _TGT).abs()
            _b = _g.sort_values('d').iloc[0]
            mac('RA' + _rt + _t, 100 * float(_b.agreement), '{:.0f}')
            mac('RA' + _rt + _t + 'LO', 100 * float(_b.agree_lo), '{:.0f}')
            mac('RA' + _rt + _t + 'HI', 100 * float(_b.agree_hi), '{:.0f}')
            mac('RA' + _rt + _t + 'N', str(int(_b.scored)), '{}')

    _bT = _C[(_C.n == 80) & (_C.rule == 'T_two_bank')].copy()
    _bT['d'] = (_bT.coverage - _TGT).abs()
    _bT = _bT.sort_values('d').iloc[0]
    mac('RAUNRESPOOL', 100 * float(_bT.ref_unresolved_among_declared) / max(1, int(_bT.declared)), '{:.0f}')
    mac('RATCEIL', 100 * float(_C[(_C.n == 80) & (_C.rule == 'T_two_bank')].coverage.max()), '{:.0f}')
    mac('RASCEIL', 100 * float(_C[(_C.n == 80) & (_C.rule == 'S_single_bank')].coverage.max()), '{:.0f}')

_ram = os.path.join(SIG, 'routeA_matched.csv')
if os.path.exists(_ram):
    _M = pd.read_csv(_ram)
    _RT = {'T_audit': 'T', 'A_averaged': 'A', 'M_both_above': 'M', 'U_interval': 'U'}
    for _n, _nt in ((20, 'TWENTY'), (80, 'EIGHTY')):
        _s = _M[_M.n == _n]
        if not len(_s):
            continue
        _tgt = 0.30
        mac('RAMCOV' + _nt, 100 * _tgt, '{:.0f}')
        mac('RAMCEIL' + _nt, 100 * float(_s[_s.rule == 'T_audit'].coverage.max()), '{:.0f}')
        for _r, _t in _RT.items():
            _g = _s[_s.rule == _r].copy()
            _g['d'] = (_g.coverage - _tgt).abs()
            _b = _g.sort_values('d').iloc[0]
            mac('RAM' + _t + _nt, 100 * float(_b.agreement), '{:.0f}')
            mac('RAM' + _t + _nt + 'LO', 100 * float(_b.agree_lo), '{:.0f}')
            mac('RAM' + _t + _nt + 'HI', 100 * float(_b.agree_hi), '{:.0f}')
            mac('RAM' + _t + _nt + 'N', str(int(_b.scored)), '{}')

    _PD = pd.read_csv(os.path.join(SIG, 'routeA_paired.csv'))\
        if os.path.exists(os.path.join(SIG, 'routeA_paired.csv')) else None
    if _PD is not None:
        _AB = {'A_averaged': 'A', 'M_both_above': 'M', 'U_interval': 'U'}
        for _n2, _nt2 in ((20, 'TWENTY'), (80, 'EIGHTY')):
            for _tg, _tt in ((0.10, 'LOW'), (0.30, 'HIGH')):
                _r2 = _PD[(_PD.n == _n2) & (_PD.target_coverage == _tg)]
                for _rk, _ab in _AB.items():
                    _q = _r2[_r2.rule == _rk]
                    if not len(_q):
                        continue
                    _q = _q.iloc[0]
                    mac('RAD' + _ab + _tt + _nt2, 100 * float(_q.difference), '{:+.0f}')
                    mac('RAD' + _ab + _tt + _nt2 + 'LO', 100 * float(_q.diff_lo), '{:+.0f}')
                    mac('RAD' + _ab + _tt + _nt2 + 'HI', 100 * float(_q.diff_hi), '{:+.0f}')
        mac('RADNSEP', str(int(_PD.separated.sum())), '{}')
        mac('RADNTOT', str(len(_PD)), '{}')
    _s20 = _M[_M.n == 20]
    _gT = _s20[_s20.rule == 'T_audit'].copy(); _gT['d'] = (_gT.coverage - .05).abs()
    _bT = _gT.sort_values('d').iloc[0]
    mac('RAMLOWCOV', 100 * float(_bT.coverage), '{:.0f}')
    mac('RAMLOWN', str(int(_bT.scored)), '{}')

_as = os.path.join(SIG, 'audit_status.csv')
if os.path.exists(_as):
    _AS = pd.read_csv(_as)
    _ST = ['invalid', 'opposite_direction', 'same_direction', 'component_only_resolved',
           'full_only_resolved', 'both_below_threshold', 'insufficient_sampling_precision']
    _SH = ['INVALID', 'OPP', 'SAME', 'COMPONLY', 'FULLONLY', 'BELOW', 'IMPRECISE']
    for _n, _t in ((20, 'TWENTY'), (80, 'EIGHTY')):
        _r = _AS[(_AS.n == _n) & (_AS.setting == 'ALL')]
        if not len(_r):
            continue
        _r = _r.iloc[0]
        mac('AUDTOT' + _t, str(int(_r.total)), '{}')
        for _c, _h in zip(_ST, _SH):
            mac('AUD' + _h + _t, str(int(_r[_c])), '{}')
        _decl = int(_r.opposite_direction) + int(_r.same_direction)
        mac('AUDDECL' + _t, str(_decl), '{}')
        mac('AUDDECLPCT' + _t, 100 * _decl / int(_r.total), '{:.0f}')
        mac('AUDABSTPCT' + _t, 100 * (int(_r.total) - _decl - int(_r.invalid)) / int(_r.total), '{:.0f}')
        mac('AUDOPPSHARE' + _t, 100 * int(_r.opposite_direction) / max(1, _decl), '{:.1f}')
        mac('AUDABST' + _t, str(int(_r.total) - _decl - int(_r.invalid)), '{}')
        mac('AUDDECLPCTX' + _t, 100 * _decl / int(_r.total), '{:.1f}')
    mac('AUDNSET', str(_AS[(_AS.n == 20) & (_AS.setting != 'ALL')].setting.nunique()), '{}')

import glob as _g3
for _coh, _pat, _tag in (('dev', 'refl_dev_*.csv', 'RFZDEV'), ('np', 'refl_np_*.csv', 'RFZCONF')):
    _fs = _g3.glob(os.path.join(root, 'readouts', 'followup', _pat))
    if not _fs:
        continue
    _D = pd.concat([pd.read_csv(f) for f in _fs])
    _D = _D[_D.m == 20]
    for _n, _t in ((10, 'HALFM'), (20, 'M'), (80, 'FOURM')):
        _x = _D[_D.n == _n]
        if not len(_x):
            continue
        _z = -_x.dlogL_reflect.values
        mac(_tag + 'N', str(int(len(_x))), '{}')
        mac(_tag + 'MED' + _t, float(np.median(_z)), '{:+.3f}')
        mac(_tag + 'ABS' + _t, float(np.median(np.abs(_z))), '{:.3f}')
        mac(_tag + 'POS' + _t, 100 * float((_z > 0).mean()), '{:.0f}')

_bd = os.path.join(SIG, 'bias_drift.csv')
if os.path.exists(_bd):
    _BD = pd.read_csv(_bd)
    for _n, _t in ((20, 'TWENTY'), (80, 'EIGHTY')):
        _a = _BD[(_BD.n == _n) & (_BD.bank == 'B') & (_BD.setting == 'ALL')]
        if len(_a):
            _a = _a.iloc[0]
            mac('QBIASR' + _t, float(_a.r_paired), '{:.2f}')
            mac('QBIASTZERO' + _t, float(_a.b_t0_med), '{:.3f}')
            mac('QBIASTONE' + _t, float(_a.b_t1_med), '{:.3f}')
            mac('QBIASSURV' + _t, 100 * float(_a.survives), '{:.0f}')
            mac('QBIASSAME' + _t, 100 * float(_a.same_sign), '{:.0f}')
        _p = _BD[(_BD.n == _n) & (_BD.bank == 'B') & (_BD.setting != 'ALL')]
        if len(_p):
            mac('QBIASNSET' + _t, str(len(_p)), '{}')
            mac('QBIASSURVLO' + _t, 100 * float(_p.survives.min()), '{:.0f}')
            mac('QBIASSURVHI' + _t, 100 * float(_p.survives.max()), '{:.0f}')
            mac('QBIASNOCANC' + _t, str(int((_p.survives >= 0.9).sum())), '{}')
            mac('QBIASBIGLO' + _t, float(_p.level_absmed.min()), '{:.3f}')
            mac('QBIASBIGHI' + _t, float(_p.level_absmed.max()), '{:.3f}')

bp = os.path.join(SIG, 'e1_banks.csv')
if os.path.exists(bp):
    BK = pd.read_csv(bp)
    for n, W_ in ((20, 'TWENTY'), (80, 'EIGHTY')):
        g = BK[(BK.n == n) & (BK.detect == 'A')]
        if not len(g):
            continue
        g = g.iloc[0]
        mac('EONERUNS' + W_, str(int(g.runs)), '{}')
        mac('EONEPAIRS' + W_, str(int(g.pairs)), '{}')
        mac('EONEELIG' + W_, str(int(g.eligible)), '{}')
        mac('EONEDETECT' + W_, str(int(g.conflicts)), '{}')
        mac('EONERATE' + W_, 100 * g.rate_of_eligible, '{:.0f}')
        mac('EONERATEALL' + W_, 100 * g.rate_of_all, '{:.0f}')
        mac('EONECOMPLETEN' + W_, str(int(g.complete)), '{}')
        mac('EONECOMPLETERATE' + W_, 100 * g.complete_rate, '{:.0f}')
        mac('EONEDIRBOTH' + W_, 100 * g.dir_both_rate, '{:.0f}')
        mac('EONEFULLDIR' + W_, 100 * g.full_dir_rate, '{:.0f}')
        mac('EONECENDIR' + W_, 100 * g.cen_dir_rate, '{:.0f}')
        h = BK[(BK.n == n) & (BK.detect == 'B')]
        if len(h):
            mac('EONEREVERSE' + W_, 100 * float(h.iloc[0].complete_rate), '{:.0f}')
    mac('EONECOMPLETE', 100 * float(BK[(BK.n == 20) & (BK.detect == 'A')].iloc[0].complete_rate), '{:.0f}')

T2 = pd.read_csv(os.path.join(SIG, 'e2_tangent.csv'))
conf = T2[T2.group == 'confirmation']
for n in (20, 80):
    for d, dw in ((0.9, 'PNINE'), (0.7, 'PSEVEN'), (0.5, 'PFIVE')):
        g = conf[(conf.n == n) & (conf.delta == d)]
        if not len(g):
            continue
        g = g.iloc[0]; t = W[n] + dw
        mac('ETWOMOVE' + t, g.move_med, '{:.3f}')
        mac('ETWOTAN' + t, g['tangent|abs_err'], '{:.4f}')
        mac('ETWOZERO' + t, g['zeroth|abs_err'], '{:.4f}')
        mac('ETWOLIN' + t, g['endpoint interpolation|abs_err'], '{:.3f}')
        mac('ETWOPAIR' + t, g.paired_tangent_minus_zeroth_med, '{:+.4f}')
        mac('ETWOPAIRLO' + t, g.paired_lo, '{:+.4f}')
        mac('ETWOPAIRHI' + t, g.paired_hi, '{:+.4f}')
        mac('ETWOSIGN' + t, 100 * g['tangent|sign'] if np.isfinite(g['tangent|sign']) else 0, '{:.0f}')
        mac('ETWOCONTAIN' + t, 100 * g.contain, '{:.0f}')
        mac('ETWOCERT' + t, 100 * g.cert_le_p1, '{:.0f}')
        mac('ETWOCERTMED' + t, g.cert_med_finite, '{:.3f}')
        mac('ETWOCERTINF' + t, str(int(g.cert_infinite)), '{}')

E3 = pd.read_csv(os.path.join(SIG, 'e3_results.csv'))
p8 = E3[(E3.group == 'pooled') & (E3.epoch == 8)].set_index('model')
mac('EPMSEGAIN', '$%+.4f$ $[%+.4f,%+.4f]$' % (p8.loc['curve+tight', 'mse_gain'],
                                              p8.loc['curve+tight', 'mse_gain_lo'],
                                              p8.loc['curve+tight', 'mse_gain_hi']), '{}')
fam8 = E3[(E3.group != 'pooled') & (E3.epoch == 8) & E3.mse_gain.notna()]
mac('EPFAMEVAL', str(len(fam8)), '{}')
mac('EPFAMTOTAL', str(E3[E3.group != 'pooled'].group.nunique()), '{}')
mac('EPFAMIMPROVE', str(int((fam8.mse_gain > 0).sum())), '{}')
mac('EPFAMMACRO', fam8.mse_gain.mean(), '{:+.4f}')
na = E3[(E3.group != 'pooled') & (E3.epoch == 8) & (E3.status != 'ok')]
mac('EPFAMNOTEVAL', na.group.iloc[0].replace('_', '\\_') if len(na) else 'none', '{}')
mac('EPFAMNOTEVALWHY', re.sub(r'^not evaluable: ', '', na.status.iloc[0]) if len(na) else '', '{}')

Z = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(OUT, 'intr_[0-9]*.csv')))])
mac('IDBADPATH', 100 * Z.frac_invalid_old.mean(), '{:.1f}')
mac('IDBADPATHMAX', 100 * Z.frac_invalid_old.max(), '{:.0f}')
mac('IDBADNEG', 100 * Z.frac_negative_old.mean(), '{:.1f}')
rs = {c: [] for c in ('L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep')}
for (des, n), g in Z.groupby(['design', 'n']):
    h = g.groupby('model')[['L'] + list(rs)].mean()
    for c in rs:
        ok = (h[c] > 0) & (h['L'] > 0)
        if ok.sum() > 10:
            rs[c].append(np.corrcoef(np.log(h['L'][ok]), np.log(h[c][ok]))[0, 1])
mac('IDRSHUFMIN', float(np.min(rs['L_shuf'])), '{:.3f}')
mac('IDRSHUFMED', float(np.median(rs['L_shuf'])), '{:.3f}')
mac('IDRMEANMIN', float(np.min(rs['L_meanB'])), '{:.3f}')
mac('IDRMEANMED', float(np.median(rs['L_meanB'])), '{:.3f}')
TR = pd.read_csv(os.path.join(OUT, 'intr_train.csv'))
w = TR[TR.epoch.isin([48, 100])].pivot_table(index=['run', 'n'], columns='epoch',
                                             values=['L', 'L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep'])
dl = {c: -(np.log(w[(c, 100)]) - np.log(w[(c, 48)])) for c in ('L', 'L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep')}
for c, t in (('L_shuf', 'SHUF'), ('L_meanB', 'MEAN'), ('L_sep', 'SEP')):
    ok = np.isfinite(dl['L']) & np.isfinite(dl[c])
    mac('IDTRR' + t, float(np.corrcoef(dl['L'][ok], dl[c][ok])[0, 1]), '{:+.2f}')
ok = np.isfinite(dl['L']) & np.isfinite(dl['L_meanB_old'])
mac('IDTRRMEANOLD', float(np.corrcoef(dl['L'][ok], dl['L_meanB_old'][ok])[0, 1]), '{:+.2f}')
D = pd.DataFrame(dl).reset_index(); ranks = sorted(D.n.unique())
tr = {}
for c in ('L_shuf', 'L_meanB', 'L_meanB_old', 'L_sep'):
    ex = one = 0
    for run, g in D.groupby('run'):
        g = g.sort_values('n')
        i0 = ranks.index(g.n.values[np.argmin(g['L'].values)])
        i1 = ranks.index(g.n.values[np.argmin(g[c].values)])
        ex += (i0 == i1); one += (abs(i0 - i1) <= 1)
    tr[c] = (ex, one)
mac('IDTRNRUNS', str(D.run.nunique()), '{}')
mac('IDTRTROUGHEX', str(tr['L_shuf'][0]), '{}')
mac('IDTRTROUGHONE', str(tr['L_shuf'][1]), '{}')
mac('IDTRTROUGHMEANEX', str(tr['L_meanB'][0]), '{}')
mac('IDTRTROUGHMEANONE', str(tr['L_meanB'][1]), '{}')

rp = os.path.join(OUT, 'rho.csv')
if os.path.exists(rp):
    R = pd.read_csv(rp)
    mac('RHOCELLS', f'{len(R):,}'.replace(',', '{,}'), '{}')
    mac('RHOALLVIOL', str(int((R.rho >= 1).sum())), '{}')
    mac('RHOHOLDS', str(int(R.holds.sum())) + ' of ' + f'{len(R):,}'.replace(',', '{,}'), '{}')
    mac('RHOMINUSMED', float(R.rho_minus.median()), '{:.2f}')
    mac('RHOPLUSMED', float(R.rho_plus.median()), '{:.2f}')
    mac('RHOGLOBALMED', float(R.rho.median()), '{:.2f}')
    wn = (R.hi - R.lo); wo = (R.hi_all - R.lo_all)
    mac('RHOWIDTHRATIO', float(wo[np.isfinite(wo)].median() / wn.median()), '{:.1f}')
    for n in (20, 80):
        mac('RHOREL' + W[n], float(R[R.n == n].rel.median()), '{:.2f}')

CP = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(root, 'continuation', 'continuation',
                                                                     'cpath_s*.csv')))
                if 'queries' not in f])
A = CP[(CP.bank == 'A') & (CP.method == 'real')].drop_duplicates(['model', 's'])
wv = A.pivot(index='model', columns='s', values='z_n80')
ov = ((wv[1.0] - wv[-1.0]) / 2).dropna()
sdz = float(wv[1.0].reindex(ov.index).std())
fmap = pd.read_csv(os.path.join(root, 'continuation', 'continuation', 'family_map.csv'))\
    .drop_duplicates('model').set_index('model')
gg = pd.DataFrame({'o': ov, 'lin': fmap.fam_broad.reindex(ov.index)}).dropna()
per_lin = gg.groupby('lin').o.apply(lambda x: float(np.sqrt((x ** 2).mean())))
mac('CTFLOORFOURMLIN', 100 * float(per_lin.mean()) / sdz, '{:.0f}')
mac('CTFLOORFOURMMED', 100 * float(ov.abs().median()) / sdz, '{:.0f}')
mac('CTFLOORLINEAGES', str(int(gg.lin.nunique())), '{}')

op = os.path.join(here, 'out_b', 'occupancy.csv')
if os.path.exists(op):
    OC = pd.read_csv(op)
    o1 = OC[OC.n == 1]
    mac('OCCMEANCLASS', float(o1.mean_occupancy.mean()), '{:.2f}')
    mac('OCCMEANQUERY', float(o1.mean_occupancy_size_biased.mean()), '{:.2f}')
    mac('OCCMEDQUERY', float(o1.median_occupancy_of_query.mean()), '{:.0f}')
    mac('OCCALONE', 100 * float(o1.frac_query_m1.mean()), '{:.0f}')
    mac('OCCWITHIN', 100 * float(o1.theory_within.mean()), '{:.0f}')
    mac('OCCSTRAD', 100 * float(o1.theory_straddling.mean()), '{:.0f}')
    mac('OCCBEYOND', 100 * float(o1.theory_beyond.mean()), '{:.0f}')
    mac('OCCSELCLASS', 100 * float(o1.measured_sel_n_is_classmate.mean()), '{:.0f}')
    mac('OCCNOCLASS', 100 * float(o1.measured_frac_no_classmate_2n.mean()), '{:.0f}')

bp = os.path.join(SIG, 'e4_bridge.csv')
if os.path.exists(bp):
    B = pd.read_csv(bp).set_index(['src', 'cohort'])
    for src, s in (('train', 'TRAIN'), ('val', 'VAL')):
        for coh, c in (('original14', 'FOURTEEN'), ('thirteen', 'THIRTEEN'), ('all_tv', 'ALL')):
            if (src, coh) in B.index:
                x = B.loc[(src, coh)]
                mac('BRIDGE' + s + c + 'N', str(int(x.N)), '{}')
                for col, t in (('n1', 'ONE'), ('n10', 'TEN'), ('n80', 'EIGHTY'), ('twonn_fit', 'TWONN')):
                    mac('BRIDGE' + s + c + t, float(x[col]), '{:+.2f}')
                mac('BRIDGE' + s + c + 'TWONNTHREE', float(x['twonn_fit']), '{:+.3f}')

sp = os.path.join(SIG, 'e6_summary.csv')
if os.path.exists(sp):
    S6 = pd.read_csv(sp); g20 = S6[S6.n == 20].sort_values('setting').reset_index(drop=True)
    NICE = {'cifar100_resnet34': 'ResNet-34 on CIFAR-100', 'cifar10_wrn16_4': 'WRN-16-4 on CIFAR-10'}
    for i, t in enumerate(('A', 'B')):
        if i < len(g20):
            x = g20.iloc[i]
            mac('ESIXSETTING' + t, NICE.get(x.setting, x.setting.replace('_', '\\_')), '{}')
            mac('ESIXRUNS' + t, str(int(x.runs)), '{}')
            mac('ESIXELIG' + t, str(int(x.eligible)), '{}')
            mac('ESIXCONF' + t, 100 * x.pooled, '{:.0f}')
            mac('ESIXCONFLO' + t, 100 * x.lo, '{:.0f}')
            mac('ESIXCONFHI' + t, 100 * x.hi, '{:.0f}')
            mac('ESIXRUNW' + t, 100 * x.run_weighted, '{:.0f}')
            mac('ESIXRUNSHIT' + t, str(int(x.runs_with_conflict)), '{}')
            mac('ESIXCROSS' + t, 100 * x.cross_bank, '{:.0f}')
    mac('ESIXSEEDS', str(int(g20.runs.max())), '{}')

cp = os.path.join(SIG, 'e7_contrast.csv')
if os.path.exists(cp):
    C7 = pd.read_csv(cp)
    PK = {'documented recipe (aug)': 'AUG', 'no augmentation (declared extension)': 'NOAUG'}
    for pkg, pt in PK.items():
        for st, stt in (('cifar100_resnet18', 'RES'), ('cifar100_vgg11', 'VGG')):
            g = C7[(C7.n == 20) & (C7.package == pkg) & (C7.setting == st)]
            if not len(g):
                continue
            x = g.iloc[0]
            for k, v, f in (('TRUE', x.true, '{:+.3f}'), ('RAND', x['rand'], '{:+.3f}'),
                            ('DIFF', x.contrast, '{:+.3f}'), ('LO', x.lo, '{:+.3f}'),
                            ('HI', x.hi, '{:+.3f}')):
                mac('ESEVEN' + pt + stt + k, float(v), f)
            mac('ESEVEN' + pt + stt + 'SEEDS',
                str(int(x.seeds_same_sign)) + ' of ' + str(int(x.seeds)), '{}')
    FT = pd.read_csv(os.path.join(SIG, 'e7_fit.csv'))
    for pkg, pt in PK.items():
        for arch, at in (('resnet18', 'RES'), ('vgg11', 'VGG')):
            for lb, lt in (('true', 'TRUE'), ('rand', 'RAND')):
                g = FT[(FT.package == pkg) & (FT.arch == arch) & (FT.labels == lb)]
                if len(g):
                    mac('ESEVENFIT' + pt + at + lt, 100 * float(g.train_acc.iloc[0]), '{:.0f}')
    MT = pd.read_csv(os.path.join(SIG, 'e7_matched.csv'))
    mm = MT[(MT.aug == 0) & (MT.target == 0.99)].iloc[0]
    mac('ESEVENMATCHTRUE', float(mm.o_true), '{:+.3f}')
    mac('ESEVENMATCHRAND', float(mm.o_rand), '{:+.3f}')
    mac('ESEVENMATCHDIFF', float(mm['diff']), '{:+.3f}')
    verdict = (
        'Over the fixed early window at $n=m$ the odd part moves about twice as far under semantic '
        'labels ($' + BS + 'ESEVENNOAUGRESTRUE$ against $' + BS + 'ESEVENNOAUGRESRAND$ without '
        'augmentation, contrast $' + BS + 'ESEVENNOAUGRESDIFF$ $[' + BS + 'ESEVENNOAUGRESLO,'
        + BS + 'ESEVENNOAUGRESHI]$, every seed agreeing), and the gap survives matching the arms at '
        'equal attained training accuracy ($' + BS + 'ESEVENMATCHTRUE$ against $' + BS
        + 'ESEVENMATCHRAND$ at $99' + BS + '%$, the random arm having memorised).  It is a '
        'difference of degree --- memorisation drives the odd part outside the null too --- and the '
        'VGG-11-BN arm never fitted the permutation')
    mac('ESEVENVERDICT', verdict, '{}')

hp = os.path.join(SIG, 'e1b_h.csv')
if os.path.exists(hp):
    HB = pd.read_csv(hp).set_index('h')
    for h in (20, 30, 40, 50):
        if h in HB.index:
            t = {20: 'TWENTY', 30: 'THIRTY', 40: 'FORTY', 50: 'FIFTY'}[h]
            mac('EONEBSTABLE' + t, 100 * float(HB.loc[h, 'direction_stable']), '{:.0f}')
            mac('EONEBCONF' + t, 100 * float(HB.loc[h, 'conflict_rate_resolved']), '{:.0f}')
            mac('EONEBCROSS' + t, 100 * float(HB.loc[h, 'complete_cross_block']), '{:.0f}')
    mac('EONEBPAIRS', str(int(HB.pairs.iloc[0])), '{}')

sp = os.path.join(SIG, 'e2_second_arch.csv')
if os.path.exists(sp):
    S2 = pd.read_csv(sp)
    for _, r in S2.iterrows():
        t = 'EARLY' if 'early' in r.endpoint else 'MATCHED'
        mac('ETWOBVGG' + t + 'TRUE', float(r.true), '{:+.3f}')
        mac('ETWOBVGG' + t + 'RAND', float(r['rand']), '{:+.3f}')
        mac('ETWOBVGG' + t + 'DIFF', float(r.contrast), '{:+.3f}')
        mac('ETWOBVGG' + t + 'LO', float(r.lo), '{:+.3f}')
        mac('ETWOBVGG' + t + 'HI', float(r.hi), '{:+.3f}')
        mac('ETWOBVGG' + t + 'SEEDS', str(int(r.same_sign)) + ' of ' + str(int(r.seeds)), '{}')
    F2 = pd.read_csv(os.path.join(SIG, 'e2_fit.csv')).set_index('labels')
    mac('ETWOBFITRAND', 100 * float(F2.loc['rand', 'train_acc']), '{:.1f}')
    mac('ETWOBFITTRUE', 100 * float(F2.loc['true', 'train_acc']), '{:.1f}')
    mac('ETWOBERRRAND', 100 * float(F2.loc['rand', 'test_err']), '{:.0f}')
    mac('ETWOBERRTRUE', 100 * float(F2.loc['true', 'test_err']), '{:.0f}')
    verdict2 = (
        'ResNet-18 moves the odd part about twice as far under semantic labels over the fixed early '
        'window ($' + BS + 'ESEVENNOAUGRESDIFF$); VGG-11-BN, once its control is made to fit, gives '
        'the \\emph{opposite} sign on that same frozen endpoint ($' + BS + 'ETWOBVGGEARLYDIFF$), '
        'its random arm developing the coupling sooner in epochs.  Matched at equal attained '
        'training accuracy --- the declared secondary endpoint --- both agree in sign ($'
        + BS + 'ESEVENMATCHDIFF$, $' + BS + 'ETWOBVGGMATCHEDDIFF$).  The primary endpoint does not '
        'replicate across architectures, so no learning-specific claim is made')
    mac('ESEVENVERDICT', verdict2, '{}')

with open(os.path.join(root, 'verification_numbers.tex'), 'w') as f:
    f.write(base + '\n% ---- additions (reversal_tests/manifest_reversal.py) ----\n')
    for k, v in out.items():
        f.write('\\newcommand{\\%s}{%s}\n' % (k, v))
    f.write('% ---- corrections to earlier values ----\n')
    for k, v in over.items():
        f.write('\\renewcommand{\\%s}{%s}\n' % (k, v))
names = re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', open(os.path.join(root, 'verification_numbers.tex')).read())
assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1][:5]
print('verification_numbers.tex:', len(names), 'macros;', len(out), 'new,', len(over), 'overridden')
print('overridden:', sorted(over))

defined = set(names) | set(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}',
                                      open(os.path.join(root, 'main_numbers.tex')).read()))
used = set()
missing = sorted(used - defined - {'TwoNN', 'GRIDE'})
if missing:
    with open(os.path.join(root, 'verification_numbers.tex'), 'a') as f:
        f.write('% ---- PENDING: no analysis has produced these yet ----\n')
        for k in missing:
            f.write('\\newcommand{\\%s}{\\textbf{??}}\n' % k)
    print('PENDING placeholders written for', len(missing), 'macros:', missing)
''',
# ---------------------------------------------------------------- results/transport/transport_numbers.py
'results/transport/transport_numbers.py': r'''import hashlib, json, os, re
import numpy as np, pandas as pd

here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
V = os.path.join(root, 'continuation', 'significance', 'results', 'focused_verification')
RES = os.path.join(here, 'results'); os.makedirs(RES, exist_ok=True)
F = {k: os.path.join(V, f) for k, f in dict(
    a1='a1_changes_verified.csv', a1ck='a1_checkpoint_verified.csv', a1sum='a1_results_by_partition_and_setting.csv',
    a1sw='a1_switch_pairs_verified.csv', a1dec='a1_correction_decomposition.csv',
    tr='transfer_change_results.csv', trck='transfer_checkpoint_results.csv', trg='transfer_gates.csv',
    nb='native_bridge_results.csv', nbck='native_bridge_predictions.csv',
    d1='third_bank_pair_results.csv', d1s='third_bank_summary.csv').items()}
sha = {k: hashlib.sha256(open(p, 'rb').read()).hexdigest() for k, p in F.items()}

base = open(os.path.join(root, 'verification_numbers.tex')).read() + open(os.path.join(root, 'main_numbers.tex')).read()
existing = set(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', base))
out, claims = {}, []

def mac(name, val, fmt='{:.2f}', src=None, unit='', what=''):
    assert re.fullmatch(r'[A-Za-z]+', name), name
    assert name not in existing and name not in out, f'macro collision: {name}'
    v = val if isinstance(val, str) else fmt.format(val)
    out[name] = v
    if src:
        claims.append(dict(macro=name, value=v, statistic=what, unit=unit, source=os.path.basename(F[src]),
                           sha256=sha[src], command='python transport/transport_numbers.py'))
    return v

def pct(x, d=1):
    return ('{:.%df}' % d).format(x)

A = pd.read_csv(F['a1'])
assert len(A) == 600 and A.run.nunique() == 20 and not A.duplicated(['run', 'partition', 'm', 'n']).any()
assert A.target_defined.all() and A[['obs_delta', 'pred_count_law', 'pred_nm']].notna().all().all()
assert np.allclose(A.loss_count_law, A.err_count_law.abs()) and np.allclose(A.loss_nm, A.err_nm.abs())
A['law'] = A.err_count_law.abs(); A['nm'] = A.err_nm.abs(); A['gain'] = A.nm - A.law
A['dZobs'] = -A.obs_delta; A['dZlaw'] = -A.pred_count_law; A['dZnm'] = -A.pred_nm
assert np.allclose((A.dZobs - A.dZlaw).abs(), A.law)
A.to_csv(os.path.join(RES, 'a1_rows.csv'), index=False)
mac('TAONERUNS', str(A.run.nunique()), src='a1', unit='runs', what='original A1 runs')
mac('TAONECELLS', str(int((A.partition == 1).sum())), src='a1', unit='change rows', what='endpoint cells per allocation')
mac('TAONEMS', ', '.join(str(m) for m in sorted(A.m.unique())), src='a1', what='occupancies m')

rs = np.random.default_rng(0); B = 20000

def strat_boot_paired(df, base_, meth):
    per = df.assign(d=df[f'loss_{base_}']-df[f'loss_{meth}']).groupby(['stratum', 'run']).d.mean().reset_index()
    arrs = [per[per.stratum == s].d.values for s in sorted(per.stratum.unique())]
    o = np.empty(B)
    for i in range(B):
        o[i] = np.mean([a[rs.integers(0, len(a), len(a))].mean() for a in arrs])
    return o

S1 = pd.read_csv(F['a1sum']).set_index('partition')
a1 = {}
for pt, x in A.groupby('partition'):
    r = {}
    for b_ in ('nm', 'zero_change', 'frozen_source_gap'):
        bs = strat_boot_paired(x, b_, 'count_law')
        if b_ == 'nm':
            r['ci'] = (np.percentile(bs, 2.5), np.percentile(bs, 97.5)); r['lb'] = np.percentile(bs, 100/60)
    r['law'], r['nm'] = x.law.mean(), x.nm.mean()
    r['red'] = 100*(1 - r['law']/r['nm'])

    r['diff'] = float(np.mean([g.groupby('run').gain.mean().mean() for _, g in x.groupby('stratum')]))
    s = S1.loc[pt]
    assert abs(r['law']-s.mae_count_law) < 1e-12 and abs(r['nm']-s.mae_nm) < 1e-12
    assert abs(r['diff']-s.diff_vs_nm) < 1e-12
    assert abs(r['lb']-s.lower98333_vs_nm) < 1e-12, ('bootstrap not reproduced', r['lb'], s.lower98333_vs_nm)
    res_ = x[x.obs_delta.abs() > .05]
    r['resolved'] = len(res_)
    r['sign_law'] = float((np.sign(res_.pred_count_law) == np.sign(res_.obs_delta)).mean())
    r['sign_nm'] = float((np.sign(res_.pred_nm) == np.sign(res_.obs_delta)).mean())
    a1[pt] = r
W1 = {1: 'ONE', 2: 'TWO'}
for pt, r in a1.items():
    w = W1[pt]
    mac(f'TA{w}LAW', r['law'], '{:.5f}', 'a1', 'log gap', f'count-law change MAE, allocation {pt}')
    mac(f'TA{w}NM', r['nm'], '{:.5f}', 'a1', 'log gap', f'n/m change MAE, allocation {pt}')
    mac(f'TA{w}RED', r['red'], '{:.1f}', 'a1', '%', f'change-MAE reduction vs n/m, allocation {pt}')
    mac(f'TA{w}REDX', r['red'], '{:.2f}', 'a1', '%', f'change-MAE reduction vs n/m, allocation {pt}')
    mac(f'TA{w}DIFF', r['diff'], '{:.4f}', 'a1', 'log gap', f'observed paired loss difference, allocation {pt}')
    mac(f'TA{w}LB', r['lb'], '{:.4f}', 'a1', 'log gap', f'one-sided 98.333% lower bound, runs resampled within strata, allocation {pt}')
    mac(f'TA{w}CILO', r['ci'][0], '{:.4f}', 'a1', 'log gap', f'95% interval low, allocation {pt}')
    mac(f'TA{w}CIHI', r['ci'][1], '{:.4f}', 'a1', 'log gap', f'95% interval high, allocation {pt}')
    mac(f'TA{w}RESOLVED', str(r['resolved']), src='a1', unit='rows', what=f'rows with |obs change|>.05, allocation {pt}')
    mac(f'TA{w}SIGNLAW', 100*r['sign_law'], '{:.1f}', 'a1', '%', f'resolved-sign agreement, count law, allocation {pt}')
    mac(f'TA{w}SIGNNM', 100*r['sign_nm'], '{:.1f}', 'a1', '%', f'resolved-sign agreement, n/m, allocation {pt}')

brk = []
for pt, x in A.groupby('partition'):
    for lab, msk in (('n=m', x.n.eq(x.m)), ('other four ratios', x.n.ne(x.m))):
        h = x[msk]; by_run = h.groupby('run').gain.mean()
        brk.append(dict(allocation=pt, subset=lab, cells=len(h), runs=by_run.size, law=h.law.mean(), nm=h.nm.mean(),
                        red=100*(1-h.law.mean()/h.nm.mean()), runs_pos=int((by_run > 0).sum())))
    brk[-2]['share'] = x.loc[x.n.eq(x.m), 'gain'].sum()/x.gain.sum()
BRK = pd.DataFrame(brk); BRK.to_csv(os.path.join(RES, 'a1_boundary_breakdown.csv'), index=False)
share_all = A.loc[A.n.eq(A.m), 'gain'].sum()/A.gain.sum()
for pt in (1, 2):
    b = BRK[(BRK.allocation == pt) & (BRK.subset == 'n=m')].iloc[0]; o = BRK[(BRK.allocation == pt) & (BRK.subset != 'n=m')].iloc[0]
    w = W1[pt]
    mac(f'TA{w}BNDRED', b.red, '{:.1f}', 'a1', '%', f'reduction at n=m, allocation {pt}')
    mac(f'TA{w}BNDPOS', f'{b.runs_pos}/{b.runs}', '{}', 'a1', 'runs', f'runs with positive mean gain at n=m, allocation {pt}')
    mac(f'TA{w}OFFRED', o.red, '{:.1f}', 'a1', '%', f'reduction away from n=m, allocation {pt}')
    mac(f'TA{w}OFFPOS', f'{o.runs_pos}/{o.runs}', '{}', 'a1', 'runs', f'runs with positive mean gain away from n=m, allocation {pt}')
    mac(f'TA{w}BNDSHARE', 100*b.share, '{:.1f}', 'a1', '%', f'share of total absolute-error gain at n=m, allocation {pt}')
mac('TABNDSHARE', 100*share_all, '{:.1f}', 'a1', '%', 'share of gain at n=m over the balanced combined grid')
eq = A[A.n.eq(A.m)]
mac('TANMUNDER', f'{int((eq.pred_nm < eq.obs_delta).sum())}/{len(eq)}', '{}', 'a1', 'rows',
    'n=m rows where n/m underpredicts the observed log-gap change')

BYR = A.groupby(['partition', 'nominal_ratio']).agg(law=('law', 'mean'), nm=('nm', 'mean'), cells=('law', 'size'),
                                                     runs=('run', 'nunique')).reset_index()
BYR.to_csv(os.path.join(RES, 'a1_by_ratio.csv'), index=False)

D = pd.read_csv(F['a1dec'])
d1r = D[D.nominal_ratio == 1]
mac('TASTRNMLO', d1r.mae_nm.min(), '{:.3f}', 'a1dec', 'log gap', 'n/m stratum MAE at n=m, min')
mac('TASTRNMHI', d1r.mae_nm.max(), '{:.3f}', 'a1dec', 'log gap', 'n/m stratum MAE at n=m, max')
mac('TASTRLAWLO', d1r.mae_law.min(), '{:.3f}', 'a1dec', 'log gap', 'count-law stratum MAE at n=m, min')
mac('TASTRLAWHI', d1r.mae_law.max(), '{:.3f}', 'a1dec', 'log gap', 'count-law stratum MAE at n=m, max')
cv = D[D.stratum == 'cifar100_vgg11']
mac('TAVGGLAWLO', cv.mae_law.min(), '{:.4f}', 'a1dec', 'log gap', 'CIFAR-100/VGG count-law MAE across ratios, min')
mac('TAVGGLAWHI', cv.mae_law.max(), '{:.4f}', 'a1dec', 'log gap', 'CIFAR-100/VGG count-law MAE across ratios, max')
assert abs(d1r.mae_nm.min()-.04378) < 5e-6 and abs(d1r.mae_nm.max()-.18410) < 5e-6

q25, q5, q2, q4 = (A[A.nominal_ratio == r] for r in (.25, .5, 2, 4))
mac('TAQUARTNEG', str(int((q25.obs_delta < -.05).sum())), src='a1', unit='rows', what='nominal .25 rows with log-gap change below -.05 (of 120)')
mac('TAHALFALL', str(int((q5.dZobs < -.05).sum())), src='a1', unit='rows', what='nominal .5 rows with dimension change below -.05 (of 120)')
mac('TAFOURALL', str(int((q4.dZobs > .05).sum())), src='a1', unit='rows', what='nominal 4 rows with dimension change above +.05 (of 120)')
mac('TATWONEG', str(int((q2.obs_delta < -.05).sum())), src='a1', unit='rows', what='nominal 2 rows with log-gap change below -.05')
mac('TATWOZERO', str(int((q2.obs_delta < 0).sum())), src='a1', unit='rows', what='nominal 2 rows with log-gap change below 0')
assert len(q5) == 120 and int((q5.dZobs < -.05).sum()) == 120 and int((q4.dZobs > .05).sum()) == 120
SW = pd.read_csv(F['a1sw'])
sw_obs = (SW.obs_lo > 0) & (SW.obs_hi < 0)
mac('TASWITCHN', str(len(SW)), src='a1sw', unit='design pairs', what='half-rank/four-rank switch pairs')
mac('TASWITCHLAW', str(int((sw_obs & (SW.pred_lo > 0) & (SW.pred_hi < 0)).sum())), src='a1sw', unit='pairs', what='switches recovered by count law')
mac('TASWITCHNM', str(int((sw_obs & (SW.nm_lo > 0) & (SW.nm_hi < 0)).sum())), src='a1sw', unit='pairs', what='switches recovered by n/m')

CK = pd.read_csv(F['a1ck'])
for pt in (1, 2):
    x = CK[CK.partition == pt]
    mac(f'TA{W1[pt]}CKRATIO', x.closs_count_law.mean()/x.closs_nm.mean(), '{:.3f}', 'a1ck', 'ratio',
        f'checkpoint loss ratio count law / n/m, allocation {pt} (a different outcome)')
    mac(f'TA{W1[pt]}CKMED', np.median(x.cerr_gate_count_law), '{:.4f}', 'a1ck', 'log gap', f'median checkpoint |log err|, allocation {pt}')
    mac(f'TA{W1[pt]}CKCELLS', str(len(x)), src='a1ck', unit='cells', what=f'checkpoint cells, allocation {pt}')
    mac(f'TA{W1[pt]}ZEROMAE', A[A.partition == pt].loss_zero_change.mean(), '{:.3f}', 'a1', 'log gap', f'zero-change baseline MAE, allocation {pt}')
    mac(f'TA{W1[pt]}FROZMAE', A[A.partition == pt].err_frozen_source_gap.abs().mean(), '{:.3f}', 'a1', 'log gap', f'frozen-source-gap change MAE, allocation {pt}')
    mac(f'TA{W1[pt]}RESWMAE', A[A.partition == pt].err_resample_with.abs().mean(), '{:.4f}', 'a1', 'log gap', f'source resampling (with replacement) change MAE, allocation {pt}')

T = pd.read_csv(F['tr'])
assert len(T) == 150 and T.run.nunique() == 10 and T.target_defined.all()
assert np.allclose(T.loss_count_law, T.err_count_law.abs()) and np.allclose(T.loss_nm, T.err_nm.abs())
T['law'] = T.err_count_law.abs(); T['nm'] = T.err_nm.abs(); T['gain'] = T.nm - T.law
T['dZobs'] = -T.obs_delta; T['dZlaw'] = -T.pred_count_law; T['dZnm'] = -T.pred_nm
T.to_csv(os.path.join(RES, 't1_rows.csv'), index=False)
G = pd.read_csv(F['trg']).set_index('scope')
rs = np.random.default_rng(0); B = 20000

def boot_pooled(df):
    per = df.assign(d=df.loss_nm-df.loss_count_law).groupby(['setting', 'run']).d.mean().reset_index()
    arrs = [per[per.setting == s].d.values for s in sorted(per.setting.unique())]
    return np.array([np.mean([a[rs.integers(0, len(a), len(a))].mean() for a in arrs]) for _ in range(B)])

t1 = {}
for lab, cc in [('pooled', T)] + [(s, T[T.setting == s]) for s in sorted(T.setting.unique())]:
    if lab == 'pooled':
        bs = boot_pooled(cc)
        diff = float(np.mean([g.groupby('run').gain.mean().mean() for _, g in cc.groupby('setting')]))
    else:
        per = cc.groupby('run').apply(lambda x: x.loss_nm.mean()-x.loss_count_law.mean(), include_groups=False).values
        bs = np.array([per[rs.integers(0, len(per), len(per))].mean() for _ in range(B)])
        diff = float(per.mean())
    g = G.loc[lab]
    lb = float(np.percentile(bs, 100/60)); ci = (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))
    assert abs(lb-g.lower98333) < 1e-12, ('T1 bootstrap not reproduced', lab)
    assert abs(float(np.mean(bs))-g.paired_diff) < 1e-12
    res_ = cc[cc.obs_delta.abs() > .05]
    t1[lab] = dict(law=cc.law.mean(), nm=cc.nm.mean(), red=100*(1-cc.law.mean()/cc.nm.mean()), diff=diff,
                   bootmean=float(np.mean(bs)), lb=lb, ci=ci, runs=cc.run.nunique(), rows=len(cc),
                   resolved=len(res_), sign_law=float((np.sign(res_.pred_count_law) == np.sign(res_.obs_delta)).mean()),
                   sign_nm=float((np.sign(res_.pred_nm) == np.sign(res_.obs_delta)).mean()),
                   ckratio=float(g.checkpoint_loss_ratio), ckmed=float(g.median_err), ckp90=float(g.p90_err))
assert abs(t1['pooled']['law'] - np.mean([t1[s]['law'] for s in t1 if s != 'pooled'])) < 1e-12
W2 = {'resnet34_cifar100': 'RES', 'wrn16_4_cifar10': 'WRN', 'pooled': 'POOL'}
for lab, r in t1.items():
    w = W2[lab]
    mac(f'TT{w}LAW', r['law'], '{:.5f}', 'tr', 'log gap', f'count-law change MAE, {lab}')
    mac(f'TT{w}NM', r['nm'], '{:.5f}', 'tr', 'log gap', f'n/m change MAE, {lab}')
    mac(f'TT{w}RED', r['red'], '{:.1f}', 'tr', '%', f'reduction, {lab}')
    mac(f'TT{w}REDX', r['red'], '{:.2f}', 'tr', '%', f'reduction, {lab}')
    mac(f'TT{w}DIFF', r['diff'], '{:.4f}', 'tr', 'log gap', f'observed paired loss difference, {lab}')
    mac(f'TT{w}BOOTMEAN', r['bootmean'], '{:.4f}', 'tr', 'log gap', f'mean of bootstrap replicates (the old export), {lab}')
    mac(f'TT{w}LB', r['lb'], '{:.4f}', 'tr', 'log gap', f'one-sided 98.333% lower bound, {lab}')
    mac(f'TT{w}CILO', r['ci'][0], '{:.4f}', 'tr', 'log gap', f'95% interval low, {lab}')
    mac(f'TT{w}CIHI', r['ci'][1], '{:.4f}', 'tr', 'log gap', f'95% interval high, {lab}')
    mac(f'TT{w}RUNS', str(r['runs']), src='tr', unit='runs', what=f'runs, {lab}')
    mac(f'TT{w}ROWS', str(r['rows']), src='tr', unit='change rows', what=f'change rows, {lab}')
    mac(f'TT{w}RESOLVED', str(r['resolved']), src='tr', unit='rows', what=f'resolved rows, {lab}')
    mac(f'TT{w}SIGNLAW', 100*r['sign_law'], '{:.0f}', 'tr', '%', f'resolved sign agreement count law, {lab}')
    mac(f'TT{w}SIGNNM', 100*r['sign_nm'], '{:.0f}', 'tr', '%', f'resolved sign agreement n/m, {lab}')
    mac(f'TT{w}CKRATIO', r['ckratio'], '{:.3f}', 'trg', 'ratio', f'checkpoint loss ratio, {lab} (a different outcome)')
    mac(f'TT{w}CKMED', r['ckmed'], '{:.4f}', 'trg', 'log gap', f'median checkpoint |log err|, {lab}')
    mac(f'TT{w}CKPNINETY', r['ckp90'], '{:.4f}', 'trg', 'log gap', f'p90 checkpoint |log err|, {lab}')
PER = T.groupby(['setting', 'run']).agg(law=('law', 'mean'), nm=('nm', 'mean')).reset_index()
PER['gain'] = PER.nm - PER.law
PER.to_csv(os.path.join(RES, 't1_per_run.csv'), index=False)
mac('TTRUNSPOS', f'{int((PER.gain > 0).sum())}/{len(PER)}', '{}', 'tr', 'runs', 'runs with positive paired gain')
ZT = pd.read_csv(F['trck'])
mac('TTCELLS', str(len(ZT)), src='trck', unit='cells', what='transfer checkpoint cells')

NB = pd.read_csv(F['nb']); NC = pd.read_csv(F['nbck'])
assert len(NB) == 8 and len(NC) == 16 and NB.run.nunique() == 4 and NB.target_defined.all()
mac('NBCELLS', str(len(NC)), src='nbck', unit='cells', what='native bridge checkpoint cells')
mac('NBVALID', str(int(NC.valid.sum())), src='nbck', unit='cells', what='valid cells')
mac('NBPAIRS', str(len(NB)), src='nb', unit='change pairs', what='native bridge change pairs')
mac('NBRUNS', str(NB.run.nunique()), src='nb', unit='runs', what='runs reused from the original cohort')
mac('NBLAW', NB.loss_count_law_selfexcl.mean(), '{:.4f}', 'nb', 'log gap', 'self-excluded count-law change MAE')
mac('NBNM', NB.loss_nm_selfexcl.mean(), '{:.4f}', 'nb', 'log gap', 'deletion-corrected n/m change MAE')
mac('NBIND', NB.loss_count_law_independent.mean(), '{:.4f}', 'nb', 'log gap', 'independent-query counts on the native cloud, change MAE')
mac('NBRED', 100*(1-NB.loss_count_law_selfexcl.mean()/NB.loss_nm_selfexcl.mean()), '{:.1f}', 'nb', '%', 'native bridge change-loss reduction')
mac('NBCKMED', float(np.median(NC.cerr_count_law_selfexcl)), '{:.4f}', 'nbck', 'log gap', 'median checkpoint |log err|, self-excluded count law')
mac('NBCKPNINETY', float(np.quantile(NC.cerr_count_law_selfexcl, .9)), '{:.4f}', 'nbck', 'log gap', 'p90 checkpoint |log err|')
mac('NBCKNMMED', float(np.median(NC.cerr_nm_selfexcl)), '{:.4f}', 'nbck', 'log gap', 'median checkpoint |log err|, deletion-corrected n/m')
mac('NBCKINDMED', float(np.median(NC.cerr_count_law_independent)), '{:.4f}', 'nbck', 'log gap', 'median checkpoint |log err|, independent counts')
mac('NBWORSE', str(int((NB.loss_count_law_selfexcl > NB.loss_nm_selfexcl).sum())), src='nb', unit='pairs',
    what='change pairs where the count law is worse than n/m')

P = pd.read_csv(F['d1']); S = pd.read_csv(F['d1s']).set_index('endpoint')
assert len(P) == 1033 and P.Y_C.notna().all()
for k in ('D_A', 'R', 'M', 'J'):
    P[k] = P[k].astype(bool)
cnt = {k: (int(P.loc[P[k], 'Y_C'].sum()), int(P[k].sum())) for k in ('R', 'M', 'D_A', 'J')}
assert cnt == {'R': (140, 218), 'M': (129, 218), 'D_A': (216, 449), 'J': (76, 231)}, cnt

fam = P[['run', 'family']].drop_duplicates().set_index('run').family
rs = np.random.default_rng(8604)
runs_by_fam = {f: g.index.values for f, g in fam.groupby(fam)}
idx_by_run = {r: g.index.values for r, g in P.groupby('run')}
bRM = []
Y = P.Y_C.values; mR = P.R.values; mM = P.M.values; mA = P.D_A.values; mJ = P.J.values
for _ in range(20000):
    picked = []
    for f, rr in runs_by_fam.items():
        picked.extend(rr[rs.integers(0, len(rr), len(rr))])
    ix = np.concatenate([idx_by_run[r] for r in picked])
    y = Y[ix]
    r_, m_ = y[mR[ix]], y[mM[ix]]
    if len(r_) and len(m_):
        bRM.append(r_.mean()-m_.mean())
lo, hi = np.percentile(bRM, 2.5), np.percentile(bRM, 97.5)
assert abs(lo-S.loc['R_minus_M', 'ci_lo']) < 1e-12 and abs(hi-S.loc['R_minus_M', 'ci_hi']) < 1e-12, (lo, hi)
for k, nm_ in (('R', 'R'), ('M', 'M'), ('D_A', 'A'), ('J', 'J')):
    mac(f'DONE{nm_}NUM', str(cnt[k][0]), src='d1', unit='pairs', what=f'third-bank complete replications in {k}')
    mac(f'DONE{nm_}DEN', str(cnt[k][1]), src='d1', unit='pairs', what=f'size of {k}')
    mac(f'DONE{nm_}PCT', 100*cnt[k][0]/cnt[k][1], '{:.1f}', 'd1', '%', f'third-bank replication rate in {k}')
gRM = 100*(cnt['R'][0]-cnt['M'][0])/cnt['R'][1]
mac('DONEGAIN', gRM, '{:.1f}', 'd1', 'points', 'p_R - p_M')
mac('DONEGAINLO', 100*lo, '{:.1f}', 'd1', 'points', '95% run-bootstrap low')
mac('DONEGAINHI', 100*hi, '{:.1f}', 'd1', 'points', '95% run-bootstrap high')
mac('DONEBOOTLEZERO', 100*float(np.mean(np.array(bRM) <= 0)), '{:.1f}', 'd1', '%', 'share of replicates at or below zero')
mac('DONEAGAIN', 100*(cnt['R'][0]/cnt['R'][1]-cnt['D_A'][0]/cnt['D_A'][1]), '{:.1f}', 'd1', 'points', 'p_R - p_A')
mac('DONEAGAINLO', 100*S.loc['R_minus_A', 'ci_lo'], '{:.1f}', 'd1s', 'points', 'p_R - p_A 95% low')
mac('DONEAGAINHI', 100*S.loc['R_minus_A', 'ci_hi'], '{:.1f}', 'd1s', 'points', 'p_R - p_A 95% high')
mac('DONEFAMS', str(len(runs_by_fam)), src='d1', unit='families', what='families resampled within')
mac('DONECOV', 100*cnt['R'][1]/1033, '{:.1f}', 'd1', '%', 'joint coverage |R|/1033')
reasons = {k: P.loc[P[k], 'C_reason'].value_counts().to_dict() for k in ('D_A', 'R', 'M', 'J')}

def f5(x): return f'{x:.5f}'.replace('0.', '.', 1) if x >= 0 else f'{x:.5f}'.replace('-0.', '$-$.', 1)
def f4(x): return f'{x:.4f}'.replace('0.', '.', 1)

rowsT = [('Original, allocation 1', f"{A.run.nunique()}", '300', a1[1]), ('Original, allocation 2', f"{A.run.nunique()}", '300', a1[2]),
         ('ResNet-34 / CIFAR-100', '5', '75', t1['resnet34_cifar100']), ('WRN-16-4 / CIFAR-10', '5', '75', t1['wrn16_4_cifar10']),
         ('Added settings, equal-weight pooled', '10', '150', t1['pooled'])]
L = [r'\begin{table}[htbp]\centering\small',
     r'\caption{\textbf{Measurement transport: change error against normalised $n/m$ rescaling.}  Change error is'
     r' $|\widehat\Delta^L_{\mathcal D}-\Delta^L_{\mathcal D}|$ in log mean gap (equivalently in $\Delta Z^{\rm QR}$),'
     r' averaged over all planned design cells with no row selection; coverage is $100\%$ in every scope.  The paired'
     r' difference is the \emph{observed} statistic ($n/m$ loss minus count-law loss, run-averaged, strata or settings'
     r' equally weighted).  Lower bounds are one-sided $98.333\%$ percentile bounds from $20{,}000$ resamples of training'
     r' runs (within strata for the original allocations, within settings when pooled).  The two original allocations'
     r' reuse the same twenty runs and are dependent robustness checks, not forty runs.}',
     r'\label{tab:transport}', r'\setlength{\tabcolsep}{3pt}',
     r'\begin{tabular}{@{}lrrrrrrr@{}}', r'\toprule',
     r'scope & runs & cells & count law & $n/m$ & reduction & paired diff. & lower bound\\', r'\midrule']
for lab, runs, cells, r in rowsT:
    L.append(f"{lab} & {runs} & {cells} & {f5(r['law'])} & {f5(r['nm'])} & {r['red']:.1f}\\% & {f5(r['diff'])} & {f4(r['lb'])}\\\\")
    if lab.endswith('2'):
        L.append(r'\addlinespace')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']
open(os.path.join(root, 'transport_table.tex'), 'w').write('\n'.join(L) + '\n')

L = [r'\begin{table}[htbp]\centering\small',
     r'\caption{\textbf{Where the original-cohort gain occurs} (descriptive).  Change MAE by nominal rank ratio,'
     r' each allocation over its twenty runs and three occupancies ($m\in\{' + ',\\,'.join(str(m) for m in sorted(A.m.unique())) + r'\}$).'
     r'  The lower block splits each allocation at $n=m$; ``runs'' counts training runs whose mean paired gain is positive.'
     r'  Design cells within a run share information and are not an uncertainty unit.}',
     r'\label{tab:transportrank}', r'\setlength{\tabcolsep}{5pt}',
     r'\begin{tabular}{@{}lrrrrrr@{}}', r'\toprule',
     r' & \multicolumn{3}{c}{allocation 1} & \multicolumn{3}{c}{allocation 2}\\',
     r'\cmidrule(lr){2-4}\cmidrule(l){5-7}',
     r'nominal $n/m$ & count law & $n/m$ & reduction & count law & $n/m$ & reduction\\', r'\midrule']
for rt in (.25, .5, 1, 2, 4):
    c = []
    for pt in (1, 2):
        b = BYR[(BYR.partition == pt) & (BYR.nominal_ratio == rt)].iloc[0]
        c += [f5(b.law), f5(b.nm), f"{100*(1-b.law/b.nm):.1f}\\%"]
    L.append(f"{rt:g} & " + ' & '.join(c) + r'\\')
L.append(r'\midrule')
L.append(r'subset & count law & $n/m$ & red.\ / runs & count law & $n/m$ & red.\ / runs\\')
L.append(r'\midrule')
for lab in ('n=m', 'other four ratios'):
    c = []
    for pt in (1, 2):
        b = BRK[(BRK.allocation == pt) & (BRK.subset == lab)].iloc[0]
        c += [f5(b.law), f5(b.nm), f"{b.red:.1f}\\% / {b.runs_pos}"]
    L.append(('$n=m$ (60 cells)' if lab == 'n=m' else 'other ratios (240)') + ' & ' + ' & '.join(c) + r'\\')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']
open(os.path.join(root, 'transport_rank_table.tex'), 'w').write('\n'.join(L) + '\n')

L = [r'\begin{table}[htbp]\centering\small',
     r'\caption{\textbf{Native-cloud bridge}: the self-excluded estimator of Equation~\ref{eq:estimator} on a target'
     r' cloud of $m=20$ images per class, four original runs (not a new cohort), $n\in\{20,80\}$, epochs 48 and 100.'
     r'  Change error in log mean gap; $n/m$ uses the own-class deletion correction.  All eight pairs are shown.}',
     r'\label{tab:nativebridge}', r'\setlength{\tabcolsep}{4pt}', r'\footnotesize',
     r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
     r' & & observed & \multicolumn{3}{c}{prediction error}\\', r'\cmidrule(l){4-6}', r'run & $n$ & $\Delta^L$ & count law & corrected $n/m$ & indep.\ counts\\', r'\midrule']
for _, r in NB.sort_values(['run', 'n']).iterrows():
    nm_ = r.run.replace('cifar100_', 'C100 ').replace('cifar10_', 'C10 ').replace('resnet18', 'ResNet-18').replace('vgg11', 'VGG-11').replace('_s', ' s')
    L.append(f"{nm_} & {r.n} & {r.obs_delta:+.4f} & {r.err_count_law_selfexcl:+.4f} & {r.err_nm_selfexcl:+.4f} & {r.err_count_law_independent:+.4f}\\\\")
L.append(r'\midrule')
L.append(f"change MAE & & & {f4(NB.loss_count_law_selfexcl.mean())} & {f4(NB.loss_nm_selfexcl.mean())} & {f4(NB.loss_count_law_independent.mean())}\\\\")
L.append(f"median checkpoint error, 16 cells & & & {f4(np.median(NC.cerr_count_law_selfexcl))} & {f4(np.median(NC.cerr_nm_selfexcl))} & {f4(np.median(NC.cerr_count_law_independent))}\\\\")
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']
open(os.path.join(root, 'native_bridge_table.tex'), 'w').write('\n'.join(L) + '\n')

L = [r'\begin{table}[htbp]\centering\small',
     r'\caption{\textbf{Third-bank replication (\texttt{D1}).}  Each selected pair is re-read on a third disjoint bank C'
     r' ($m=20$, allocation seed 8603); \emph{confirmed} means both changes exceed $.05$ on C and keep the'
     r' directions seen on bank A.  The 1{,}033 consecutive pairs at $n=m$ are the coverage denominator, not a replication category.'
     r'  Interval: $20{,}000$ resamples of runs within $' + str(len(runs_by_fam)) + r'$ families.}',
     r'\label{tab:done}', r'\setlength{\tabcolsep}{5pt}',
     r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
     r'selection & pairs & confirmed & below $.05$ & direction changed & rate\\', r'\midrule']
labs = {'R': r'$R$: A and B resolve (rule)', 'M': r'$M$: A margin, matched count',
        'D_A': r'$A$: all A-eligible', 'J': r'$J$: rejected by B'}
for k in ('R', 'M', 'D_A', 'J'):
    rr = reasons[k]
    L.append(f"{labs[k]} & {cnt[k][1]} & {rr.get('confirmed', 0)} & {rr.get('unresolved magnitude', 0)} & "
             f"{rr.get('direction change', 0)} & {100*cnt[k][0]/cnt[k][1]:.1f}\\%\\\\")
L += [r'\midrule',
      f"$p_R-p_M$ & \\multicolumn{{5}}{{r}}{{{gRM:+.1f} points, 95\\% [{100*lo:.1f}, {100*hi:.1f}]}}\\\\",
      f"$p_R-p_A$ & \\multicolumn{{5}}{{r}}{{{100*(cnt['R'][0]/cnt['R'][1]-cnt['D_A'][0]/cnt['D_A'][1]):+.1f} points, 95\\% [{100*S.loc['R_minus_A','ci_lo']:.1f}, {100*S.loc['R_minus_A','ci_hi']:.1f}]}}\\\\",
      r'\bottomrule', r'\end{tabular}', r'\end{table}']
open(os.path.join(root, 'd1_table.tex'), 'w').write('\n'.join(L) + '\n')

with open(os.path.join(root, 'transport_numbers.tex'), 'w') as fh:
    fh.write('% generated by transport/transport_numbers.py -- do not edit\n')
    for k, v in out.items():
        fh.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')
pd.DataFrame(claims).to_csv(os.path.join(RES, 'claims_transport.csv'), index=False)
json.dump(dict(inputs={k: dict(path=os.path.relpath(p, root), sha256=sha[k]) for k, p in F.items()},
               a1={int(k): {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in a1.items()},
               t1={k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in t1.items()},
               d1=dict(counts=cnt, reasons=reasons, gain=gRM, ci=[100*lo, 100*hi])),
          open(os.path.join(RES, 'transport_summary.json'), 'w'), indent=1, default=float)
print(f'wrote {len(out)} macros; bootstraps reproduced (A1, T1, D1)')
print(BRK.round(5).to_string(index=False)); print('combined share', round(share_all, 4))
for k, r in t1.items():
    print(k, {kk: (round(v, 6) if isinstance(v, float) else v) for kk, v in r.items()})
''',
# ---------------------------------------------------------------- results/shapley/manifest_shapley.py
'results/shapley/manifest_shapley.py': r'''import json, os, re
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
base = ''.join(open(os.path.join(root, f)).read() for f in ('main_numbers.tex', 'verification_numbers.tex', 'transport_numbers.tex'))
existing = set(re.findall(r'\\newcommand\{\\([A-Za-z]+)\}', base))
out = {}
def mac(k, v, fmt='{:+.2f}'):
    assert re.fullmatch(r'[A-Za-z]+', k) and k not in existing and k not in out, k
    out[k] = v if isinstance(v, str) else fmt.format(v)

sh = pd.read_csv(os.path.join(root, 'readouts', 'roadmap', 'shapley_density.csv'))
g = sh.groupby('n')[['dlogd', 'phi_mu', 'phi_s', 'phi_U']].mean()
assert np.allclose(g[['phi_mu', 'phi_s', 'phi_U']].sum(1), g.dlogd, atol=1e-12)
for n, t in ((10, 'TEN'), (80, 'EIGHTY')):
    for c, tc in (('dlogd', 'D'), ('phi_mu', 'MU'), ('phi_s', 'S'), ('phi_U', 'U')):
        mac(f'SHMEAN{tc}{t}', g.loc[n, c], '{:+.3f}')

r = pd.read_csv(os.path.join(root, 'continuation', 'continuation', 'replication_check.csv')).set_index(['cohort', 'n'])
mac('RFABSDEVFOURM', r.loc[('dev24', 80), 'med_abs_dlogL'], '{:.3f}')
mac('RFABSCONFFOURM', r.loc[('np55', 80), 'med_abs_dlogL'], '{:.3f}')

R = pd.read_csv(os.path.join(here, 'raw', 'centroid_rank_check.csv'))
assert (R.rank_1e8 == 99).all()
mac('RKNETS', str(len(R)), '{}'); mac('RKMINRATIO', R.s_Km1_over_s1.min(), '{:.3f}')
mac('RKNULLMAX', f'{R.s_K_over_s1.max():.0e}'.replace('e-15', '\\times10^{-15}'), '{}')

Lg = pd.read_csv(os.path.join(here, 'results', 'lineage.csv'))
nw, lw, lo = Lg.iloc[0], Lg.iloc[1], Lg.iloc[2:]
assert lo.crossing.notna().all()
mac('LINNLIN', str(int(nw.lineages)), '{}'); mac('LINNETS', str(int(nw.networks)), '{}')
mac('LINNWONE', nw.r1); mac('LINNWEIGHTY', nw.r80); mac('LINLWONE', lw.r1); mac('LINLWEIGHTY', lw.r80)
mac('LINLOOPOSMIN', lo.pos_max.min()); mac('LINLOONEGMAX', lo.neg_min.max())
mac('LINLOOXLO', lo.crossing.min(), '{:.1f}'); mac('LINLOOXHI', lo.crossing.max(), '{:.1f}')
mac('LINNWX', nw.crossing, '{:.1f}'); mac('LINLWX', lw.crossing, '{:.1f}')
v = lo.set_index('variant'); mac('LINDROPVITN', str(int(v.loc['drop vit', 'dropped'])), '{}')
mac('LINDROPVITONE', v.loc['drop vit', 'r1']); mac('LINDROPVITEIGHTY', v.loc['drop vit', 'r80'])

j = os.path.join(here, 'results', 'expAB_macros.json')
if os.path.exists(j):
    for k, v in json.load(open(j)).items():
        mac(k, v, '{}')
else:
    for k in ('EXPALEDGER', 'EXPBLEDGER'):
        mac(k, 'PENDING', '{}')
with open(os.path.join(root, 'shapley_numbers.tex'), 'w') as fh:
    fh.write('% generated by shapley/manifest_shapley.py -- do not edit\n')
    for k, v in out.items():
        fh.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')
print(len(out), 'macros'); print({k: out[k] for k in list(out)[:14]})
''',
# ---------------------------------------------------------------- results/analysis/scripts/band_analyze.py
'results/analysis/scripts/band_analyze.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import glob, os, numpy as np, pandas as pd
P = _SUPP_ROOT + '/results/'
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = pd.concat([pd.read_csv(f) for f in glob.glob(P + 'readouts/roadmap/interv_dev*.csv')]); d = d[d.exp == 'E1']
rows = []
for eps in (0.1, 0.3, 1.0):
    for n in (5, 10, 15, 20):
        g = d[(d.eps == eps) & (d.n == n)].pivot_table(index='model', columns='t', values='L')
        dl = g[0.99] - g[0.0]
        rows.append(dict(eps=eps, n=n, N=len(dl), median_dL=dl.median(), n_pos=int((dl > 0).sum())))
T = pd.DataFrame(rows); T.to_csv(os.path.join(H, 'data/band/band_results.csv'), index=False)
p = T[(T.eps == 0.1) & T.n.isin([10, 15])]
verdict = 'PASS' if ((p.median_dL > 0) & (p.n_pos >= 18)).all() else 'FAIL'
src = '% data/band/band_results.csv (scripts/band_analyze.py; prereg experiments/trajectory/PREREG_BAND_ADDITIVITY.md)'
L = [f'\\newcommand{{\\BAVERDICT}}{{{verdict}}} {src}']
for _, r in T.iterrows():
    tag = {0.1: 'A', 0.3: 'B', 1.0: 'C'}[r.eps] + {5: 'FIVE', 10: 'TEN', 15: 'FIFTEEN', 20: 'TWENTY'}[r.n]
    L.append(f'\\newcommand{{\\BADL{tag}}}{{{r.median_dL:+.2f}}} {src}: median change in L_n, eps={r.eps}, n={r.n}')
    L.append(f'\\newcommand{{\\BAPOS{tag}}}{{{int(r.n_pos)}}} {src}: networks with L_n rising, of {int(r.N)}')
open(os.path.join(H, 'numbers/m04_band.tex'), 'w').write('\n'.join(L) + '\n')
print(T.round(3).to_string(index=False)); print('verdict', verdict)
''',
# ---------------------------------------------------------------- results/analysis/scripts/contr_emit.py
'results/analysis/scripts/contr_emit.py': r'''import pandas as pd
from pathlib import Path
P = Path(__file__).resolve().parents[2]
d = pd.read_csv(P / "imagenet" / "contraction.csv")
names = {40: "TWOM", 80: "FOURM"}
out = ["% Generated by scripts/contr_emit.py from P/imagenet/contraction.csv (protocol 101; 194 networks, K=100, m=20).",
       "% Medians over networks at n = 2m (TWOM) and 4m (FOURM); the n = m values and CONTRMEASFOURM are in m11_records_a.tex."]
for n, tag in names.items():
    g = d[d.n == n]
    vals = {"MEAS": g.measured.median(), "OCC": g.occ_only.median(), "FULL": g.full_local.median(),
            "ERROCC": (g.occ_only - g.measured).abs().median(), "ERRFULL": (g.full_local - g.measured).abs().median()}
    for k, v in vals.items():
        if k == "MEAS" and tag == "FOURM":
            continue
        fmt = "{:.3f}" if k.startswith("ERR") else "{:+.3f}"
        out.append(f"\\newcommand{{\\CONTR{k}{tag}}}{{{fmt.format(v).replace('+', '+') }}} % n={n}")
Path(__file__).resolve().parents[1].joinpath("numbers", "m09_contraction.tex").write_text("\n".join(out) + "\n")
print("\n".join(out))
''',
# ---------------------------------------------------------------- results/analysis/scripts/diagnostic.py
'results/analysis/scripts/diagnostic.py': r'''import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from num_common import M, err_matched, lineage_map
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = err_matched(); lm = lineage_map()
c = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'mech/cen_*.csv')], ignore_index=True)
G = c.groupby(['model', 'n'])[['L', 'tight', 'cent_cv']].mean().reset_index()
COLL = {'TV': 'torchvision', 'TIMM': 'timm', 'NP': 'held-out', 'FAM': 'recipe groups', 'R50': 'ResNet-50 recipes'}
rng = np.random.default_rng(20260925); rows = []
def fit(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None); yhat = X @ beta
    return beta, 1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()
for coll in list(COLL) + ['pooled']:
    names = lm.index if coll == 'pooled' else lm.index[lm.zoo == coll]
    for n in (1, 10, 20, 40, 80):
        g = G[(G.n == n) & G.model.isin(names)].set_index('model').dropna()
        if len(g) < 10: continue
        lt = np.log(g.tight.values); ld = np.log(g.cent_cv.values); y = g.L.values; le = np.log(E.reindex(g.index).values)
        zt = (lt - lt.mean()) / lt.std(); zd = (ld - ld.mean()) / ld.std()
        X = np.column_stack([np.ones_like(zt), zt, zd, zt * zd]); X_two = X[:, :3]
        b, r2 = fit(X, y); _, r2n = fit(X_two, y)
        bs = []
        for _ in range(1000):
            i = rng.integers(0, len(y), len(y)); bb, _ = fit(X[i], y[i]); bs.append(bb)
        lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        rtd = np.corrcoef(zt, zd)[0, 1]; vif = 1 / (1 - rtd ** 2)
        rows.append(dict(collection=COLL.get(coll, coll), n=n, N=len(y), R2=r2, R2_noint=r2n,
                         b_tau=b[1], b_tau_lo=lo[1], b_tau_hi=hi[1], b_disp=b[2], b_disp_lo=lo[2], b_disp_hi=hi[2],
                         b_int=b[3], b_int_lo=lo[3], b_int_hi=hi[3], r_tau_disp=rtd, vif=vif,
                         r_tau_err=np.corrcoef(lt, le)[0, 1], r_disp_err=np.corrcoef(ld, le)[0, 1],
                         interpret=abs(rtd) <= 0.7))
T = pd.DataFrame(rows); T.to_csv(os.path.join(H, 'data/diagnostic/diagnostic.csv'), index=False)
pd.set_option('display.width', 250)
print(T[['collection', 'n', 'N', 'R2', 'R2_noint', 'b_tau', 'b_disp', 'b_int', 'b_int_lo', 'b_int_hi', 'r_tau_disp', 'r_tau_err', 'r_disp_err', 'interpret']].round(2).to_string(index=False))

S = []
for n in (1, 5, 10, 14, 20, 40, 80):
    g = G[G.n == n].dropna(); lt = np.log(g.tight.values); ld = np.log(g.cent_cv.values)
    X = np.column_stack([np.ones(len(g)), lt, ld]); b = np.linalg.lstsq(X, g.L.values, rcond=None)[0]
    S.append(dict(n=n, slope_tau=b[1], slope_disp=b[2]))
S = pd.DataFrame(S); S.to_csv(os.path.join(H, 'data/diagnostic/diagnostic_slopes.csv'), index=False)
src = '% data/diagnostic/*.csv (scripts/diagnostic.py; prereg protocol file; descriptive)'
P_ = T[T.collection == 'pooled'].set_index('n'); L = []
w = {1: 'ONE', 10: 'TEN', 20: 'TWENTY', 40: 'FORTY', 80: 'EIGHTY'}
for n, t in w.items():
    L.append(f'\\newcommand{{\\DOR{t}}}{{{P_.loc[n, "R2"]:.2f}}} {src}: pooled R2 of L_n on the two factors and their product, n={n}')
colls = T[(T.collection != 'pooled') & (T.n == 10)]
L.append(f'\\newcommand{{\\DORTENLO}}{{{colls.R2.min():.2f}}} {src}: smallest per-collection R2 at n=10')
L.append(f'\\newcommand{{\\DORTENHI}}{{{colls.R2.max():.2f}}} {src}: largest per-collection R2 at n=10')
up = T[(T.collection != 'pooled') & T.n.isin([40, 80])]
L.append(f'\\newcommand{{\\DORUPLO}}{{{up.R2.min():.2f}}} {src}: smallest per-collection R2 at 2m, 4m')
L.append(f'\\newcommand{{\\DORUPHI}}{{{up.R2.max():.2f}}} {src}: largest per-collection R2 at 2m, 4m')
cc = T[(T.collection != 'pooled') & (T.n == 10)]
L.append(f'\\newcommand{{\\DOFACLO}}{{{cc.r_tau_disp.abs().min():.2f}}} {src}: smallest |r(log tau, log t)| over collections')
L.append(f'\\newcommand{{\\DOFACHI}}{{{cc.r_tau_disp.abs().max():.2f}}} {src}: largest')
s_ = S.set_index('n')
for n, t in {1: 'ONE', 10: 'TEN', 14: 'FOURTEEN', 20: 'TWENTY', 80: 'EIGHTY'}.items():
    L.append(f'\\newcommand{{\\DOSLOPE{t}}}{{{s_.loc[n, "slope_tau"]:+.2f}}} {src}: pooled slope of L_n on log tau, n={n}')
open(os.path.join(H, 'numbers/m05_diagnostic.tex'), 'w').write('\n'.join(L) + '\n')
print(S.round(3).to_string(index=False))
''',
# ---------------------------------------------------------------- results/analysis/scripts/dups_emit.py
'results/analysis/scripts/dups_emit.py': r'''import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dups_common import OUT, HERE

J1 = json.load(open(os.path.join(OUT, 't1_summary.json')))
J2 = json.load(open(os.path.join(OUT, 't2_summary.json')))
J3 = json.load(open(os.path.join(OUT, 't3_summary.json')))

def sf2(x, signed=False):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return 'n/a'
    if x == 0:
        return '0'
    e = math.floor(math.log10(abs(x))); v = round(x, 1 - e)
    if v != 0 and math.floor(math.log10(abs(v))) > e:
        e += 1; v = round(x, 1 - e)
    s = f'{v:.{max(0, 1 - e)}f}'
    return ('+' + s if signed and v > 0 else s).replace('-', '$-$')

L = ['% near-duplicate depth, tests 1-3.  Generated by scripts/dups_emit.py.',
     '% Pre-registrations: experiments/trajectory/PREREG_DUPS_T1.md (Fri Sep 25 17:17:54 BST 2026),',
     '%   PREREG_DUPS_T2.md (Fri Sep 25 17:19:46 BST 2026), PREREG_DUPS_T3.md (Fri Sep 25 17:20:57 BST 2026).']

def mac(name, val, src):
    L.append(f'\\newcommand{{\\{name}}}{{{val}}} % {src}')

S1 = 'data/dups/t1_summary.json'
mac('DUnUse', J1['n_usable'], f'{S1} n_usable: networks passing the pre-registered 1-NN head-check bar (>= 0.10); exact count')
mac('DUnExcl', len(J1['excluded']), f'{S1} excluded ({", ".join(J1["excluded"])}): 1-NN accuracy {J1["nn1_min"]}; exact count')
mac('DUsMean', sf2(J1['s_mean']), f'{S1} s_mean = {J1["s_mean"]:.4f}: mean over networks of the mean structural near-duplicate count')
mac('DUsMedian', sf2(J1['s_median']), f'{S1} s_median = {J1["s_median"]:.4f}')
mac('DUsQlo', sf2(J1['s_q25']), f'{S1} s_q25 = {J1["s_q25"]:.4f} (IQR over networks, lower)')
mac('DUsQhi', sf2(J1['s_q75']), f'{S1} s_q75 = {J1["s_q75"]:.4f} (IQR over networks, upper)')
mac('DUsCIlo', sf2(J1['s_ci95_family'][0]), f'{S1} s_ci95_family[0] = {J1["s_ci95_family"][0]:.4f} (family-clustered, 2000 resamples)')
mac('DUsCIhi', sf2(J1['s_ci95_family'][1]), f'{S1} s_ci95_family[1] = {J1["s_ci95_family"][1]:.4f}')
mac('DUsMin', sf2(J1['s_min']), f'{S1} s_min = {J1["s_min"]:.4f}')
mac('DUsMax', sf2(J1['s_max']), f'{S1} s_max = {J1["s_max"]:.4f}')
mac('DUsSlope', sf2(J1['slope_implied']), f'{S1} slope_implied = s/999 = {J1["slope_implied"]:.6f} (fitted \\KAFFA = 0.0016)')
mac('DUsVerdict', 'failed' if not J1['PASS'] else 'passed', f'{S1} PASS = {J1["PASS"]} (criterion s in [1.2, 2.2])')
mac('DUsSlopeVerdict', 'inconsistent' if not J1['CONSISTENT_with_slope'] else 'consistent',
    f'{S1} CONSISTENT_with_slope = {J1["CONSISTENT_with_slope"]} (s in [1.4985, 1.6983])')
W = J1['wordnet']
mac('DUwnMean', sf2(W['W_mean']), f'{S1} wordnet.W_mean = {W["W_mean"]:.4f}: mean WordNet siblings per class (shared immediate parent, devkit meta.mat)')
mac('DUwnFirst', sf2(W['W_first_parent_only']), f'{S1} wordnet.W_first_parent_only = {W["W_first_parent_only"]:.4f}')
mac('DUwnZero', sf2(W['frac_w0']), f'{S1} wordnet.frac_w0 = {W["frac_w0"]:.4f}: share of classes with no sibling')

S2 = 'data/dups/t2_summary.json'
word = {1: 'one', 2: 'two', 4: 'four', 8: 'eight', 16: 'sixteen'}
mac('DUtwoN', J2['n_networks'], f'{S2} n_networks; exact count')
for d in J2['depths']:
    q = word[d['q']]
    mac(f'DUrcen{q}', sf2(d['r_cen'], True), f'{S2} depths[q={d["q"]}].r_cen = {d["r_cen"]:.4f} (n = {d["n"]}, K = 1000, m = 5)')
    mac(f'DUrcen{q}lo', sf2(d['lo'], True), f'{S2} depths[q={d["q"]}].lo = {d["lo"]:.4f} (family-clustered 95%)')
    mac(f'DUrcen{q}hi', sf2(d['hi'], True), f'{S2} depths[q={d["q"]}].hi = {d["hi"]:.4f}')
    if math.isfinite(d['r_full']):
        mac(f'DUrfull{q}', sf2(d['r_full'], True), f'{S2} depths[q={d["q"]}].r_full = {d["r_full"]:.4f} (full estimate, same draws)')
rd = J2['reproduction']['max_rel_dev']; ex = math.floor(math.log10(rd))
mac('DUtwoRepro', f'${rd / 10 ** ex:.1f}\\times10^{{{ex}}}$', f'{S2} reproduction.max_rel_dev = {J2["reproduction"]["max_rel_dev"]:.3e} vs sweeps/purgrid K1000_m5')
mac('DUtwoVerdict', 'failed' if not J2['PASS'] else 'passed', f'{S2} PASS = {J2["PASS"]}')

S3 = 'data/dups/t3_summary.json'
ab = 'ABC'
mac('DUthreeN', J3['n_networks'], f'{S3} n_networks; exact count')
for d in J3['draws']:
    k = ab[d['draw']]
    for key, nm in (('nstar_heavy', 'NstarHeavy'), ('nstar_light', 'NstarLight'), ('qdup_heavy', 'QdupHeavy'),
                    ('qdup_light', 'QdupLight'), ('delta_nstar', 'DeltaNstar'), ('pred', 'Pred'), ('ratio', 'Ratio')):
        mac(f'DU{nm}{k}', sf2(d[key]), f'{S3} draws[{d["draw"]}].{key} = {d[key]:.4f}')
for des in ('heavy', 'light'):
    v = J3['pooled_paper_convention'][des]['nstar_log']
    mac(f'DUNstar{des.capitalize()}Pooled', sf2(v), f'{S3} pooled_paper_convention.{des}.nstar_log = {v:.4f} (log of draw-mean dhat, log-interpolated zero; descriptive)')
mac('DUthreePassed', sum(d['draw_pass'] for d in J3['draws']), f'{S3} draws passing (of 3); exact count')
mac('DUthreeVerdict', 'failed' if not J3['PASS'] else 'passed', f'{S3} PASS = {J3["PASS"]}')

path = os.path.join(HERE, 'numbers', 'm06_duplicates.tex')
open(path, 'w').write('\n'.join(L) + '\n'); print(open(path).read())
''',
# ---------------------------------------------------------------- results/analysis/scripts/dups_t1_analyze.py
'results/analysis/scripts/dups_t1_analyze.py': r'''import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dups_common import OUT, read_shards, t1_arrays, wordnet, FamBoot, lineage

T, nsh = read_shards('t1')
assert nsh == 24 and len(T) == 222 and T.model.is_unique, (nsh, len(T))
names, S, R, A = t1_arrays()
assert list(names) == list(T.model) and np.array_equal(A.sum(2), S)
ok = T.nn1_uni2000 >= 0.10
U = T[ok].reset_index(drop=True)
s = U.s_net.values
fb = FamBoot(list(U.model))
lo, hi = fb.ci(lambda ii: s[ii].mean())
LO_C, HI_C = 0.0015 * 999, 0.0017 * 999

J = wordnet(); L = J['leaves']
par = {r['cls']: set(r['parents']) for r in L}
w = np.array([sum(1 for b in range(1000) if b != a and par[a] & par[b]) for a in range(1000)])
first = {r['cls']: r['parents'][0] for r in L}
w1 = np.array([sum(1 for b in range(1000) if b != a and first[a] == first[b]) for a in range(1000)])
W = float(w.mean())

summ = dict(
    n_networks=int(len(T)), n_usable=int(ok.sum()), excluded=list(T.model[~ok]),
    nn1_min=float(T.nn1_uni2000.min()), nn1_median=float(T.nn1_uni2000.median()),
    ncm_min=float(T.ncm_acc.min()), ncm_median=float(T.ncm_acc.median()),
    s_mean=float(s.mean()), s_median=float(np.median(s)), s_q25=float(np.percentile(s, 25)), s_q75=float(np.percentile(s, 75)),
    s_min=float(s.min()), s_max=float(s.max()), s_ci95_family=[lo, hi], n_families=fb.nfam,
    s_by_pop={p: float(g.s_net.mean()) for p, g in U.groupby('pop')},
    frac_classes_s0_median=float(U.frac_s0.median()),
    criterion_interval=[1.2, 2.2], PASS=bool(1.2 <= s.mean() <= 2.2),
    slope_implied=float(s.mean() / 999), slope_fit=0.0016, slope_ci=[0.0015, 0.0017], s_consistent_interval=[LO_C, HI_C],
    CONSISTENT_with_slope=bool(LO_C <= s.mean() <= HI_C),
    ci_overlaps_consistent_interval=bool(hi >= LO_C and lo <= HI_C),
    wordnet=dict(W_mean=W, W_median=float(np.median(w)), frac_w0=float((w == 0).mean()), W_first_parent_only=float(w1.mean()),
                 leaves_multi_parent=J['info']['leaves_multi_parent'], n_parents=J['info']['n_distinct_parents'],
                 W_in_1p2_2p2=bool(1.2 <= W <= 2.2), tree_json_agreement=J['info']['tree_json_parent_agrees']),
)
T.to_csv(os.path.join(OUT, 't1_per_network.csv'), index=False)
pd.DataFrame(dict(cls=np.arange(1000), wnid=[r['wnid'] for r in L], words=[r['words'] for r in L], w_siblings=w,
                  s_a_mean_over_nets=S[ok.values].mean(0), s_a_median_over_nets=np.median(S[ok.values], 0))).to_csv(
    os.path.join(OUT, 't1_per_class.csv'), index=False)
json.dump(summ, open(os.path.join(OUT, 't1_summary.json'), 'w'), indent=1)
print(json.dumps(summ, indent=1))
''',
# ---------------------------------------------------------------- results/analysis/scripts/dups_t2_analyze.py
'results/analysis/scripts/dups_t2_analyze.py': r'''import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dups_common import P, OUT, read_shards, err_matched, FamBoot, pearson

T, nsh = read_shards('t2')
assert nsh == 24 and T.model.nunique() == 222
t1 = pd.read_csv(os.path.join(OUT, 't1_per_network.csv')).set_index('model')

USE_ALL = list(t1.index); USE_221 = list(t1.index[t1.nn1_uni2000 >= 0.10])
M = 5; QS = (1, 2, 4, 8, 16)

G = pd.concat([pd.read_csv(f) for f in glob.glob(P + 'imagenet/sweeps/purgrid_[0-9]*.csv')], ignore_index=True)
assert not G[G.design == 'K1000_m5'].duplicated(['model', 'draw', 'n']).any()
G = G[G.design == 'K1000_m5'].set_index(['model', 'draw', 'n']).dhat
F = T[T.kind == 'full'].set_index(['model', 'draw', 'n']).dhat
common = F.index.intersection(G.index)
rel = (F.loc[common] / G.loc[common] - 1).abs()
repro = dict(cells_compared=int(len(common)), cells_expected=int(len(F)), max_rel_dev=float(rel.max()),
             PASS=bool(len(common) == len(F) and rel.max() <= 1e-6))

E = np.log(err_matched())
C = T[T.kind == 'cen']

def run(use):
    XC = np.log(C.groupby(['model', 'n']).dhat.mean().unstack()).loc[use]
    XF = np.log(F.groupby(['model', 'n']).mean().unstack()).loc[use]
    y = E.reindex(use).values
    fb = FamBoot(list(use))
    rows = []
    for q in QS:
        n = q * M; x = XC[n].values
        r = pearson(x, y); lo, hi = fb.ci(lambda ii: pearson(x[ii], y[ii]))
        per_draw = [pearson(np.log(C[(C.n == n) & (C.draw == s)].set_index('model').dhat.loc[use]).values, y) for s in range(3)]
        pops = {p: pearson(XC.loc[g, n], E.reindex(g)) for p, g in t1.loc[use].groupby('pop').groups.items()}
        rows.append(dict(q=q, n=n, r_cen=r, lo=lo, hi=hi, excl_zero_neg=bool(hi < 0), r_draw0=per_draw[0], r_draw1=per_draw[1],
                         r_draw2=per_draw[2], r_full=pearson(XF[n].values, y) if n in XF else np.nan,
                         r_main=pops.get('main'), r_NP=pops.get('NP'), r_FAM=pops.get('FAM')))
    D = pd.DataFrame(rows)
    extra = {int(n): pearson(XC[n].values, y) for n in XC.columns}
    c1 = bool(D.loc[D.q == 1, 'r_cen'].iloc[0] >= 0)
    sub = D[D.q >= 2]
    c2 = bool(((sub.r_cen < 0) & sub.excl_zero_neg).all())
    return D, dict(n_networks=int(len(use)), n_families=fb.nfam, depths=rows, r_cen_all_n=extra,
                   cond_q1_nonneg=c1, cond_q_ge2_neg_excl_zero=c2, PASS=bool(c1 and c2))

D, summ = run(USE_ALL)
D2, summ2 = run(USE_221)
summ['reproduction'] = repro; summ['sens_221_no_alexnet'] = summ2
pd.concat([D.assign(set='primary_222'), D2.assign(set='sens_221')]).to_csv(os.path.join(OUT, 't2_depth.csv'), index=False)
json.dump(summ, open(os.path.join(OUT, 't2_summary.json'), 'w'), indent=1, default=float)
print(D.round(3).to_string(index=False)); print(D2.round(3).to_string(index=False))
print(json.dumps({k: v for k, v in summ.items() if k not in ('depths', 'sens_221_no_alexnet')}, indent=1, default=float))
print('sens_221 PASS', summ2['PASS'])
''',
# ---------------------------------------------------------------- results/analysis/scripts/dups_t3_analyze.py
'results/analysis/scripts/dups_t3_analyze.py': r'''import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dups_common import OUT, RAW, read_shards, t1_arrays, err_matched, pearson

M = 20
T, nsh = read_shards('t3')
assert nsh == 24 and T.model.nunique() == 222
t1 = pd.read_csv(os.path.join(OUT, 't1_per_network.csv')).set_index('model')
DES = json.load(open(os.path.join(RAW, 't3_0_designs.json')))
names, S, R, A = t1_arrays()
E = np.log(err_matched())

def crossing(prof, log=False):
    ns, rs = prof.index.values.astype(float), prof.values
    for i in range(len(ns) - 1):
        if rs[i] > 0 >= rs[i + 1]:
            t = rs[i] / (rs[i] - rs[i + 1])
            return float(np.exp(np.log(ns[i]) + t * (np.log(ns[i + 1]) - np.log(ns[i])))) if log else float(ns[i] + t * (ns[i + 1] - ns[i]))
    return np.nan

def analyse(use, tag):
    ui = np.array([names.index(m) for m in use]); y = E.reindex(use).values
    prof_rows, draw_rows = [], []
    for s in range(3):
        rec = {}
        for des in ('heavy', 'light'):
            g = T[(T.design == des) & (T.draw == s)]
            X = np.log(g.pivot(index='model', columns='n', values='dhat').loc[use])
            prof = pd.Series({n: pearson(X[n].values, y) for n in X.columns}).sort_index()
            cls = np.array(DES[f'{des}_{s}']['cls'])
            q_net = A[np.ix_(ui, cls, cls)].sum((1, 2)) / len(cls)
            rec[des] = dict(nstar=crossing(prof), nstar_log=crossing(prof, log=True), qdup=float(q_net.mean()),
                            qdup_median=float(np.median(q_net)))
            for n, r in prof.items():
                prof_rows.append(dict(set=tag, design=des, draw=s, n=int(n), r=r))
        delta = rec['heavy']['nstar'] - rec['light']['nstar']; pred = M * (rec['heavy']['qdup'] - rec['light']['qdup'])
        ratio = delta / pred if pred != 0 else np.nan
        ok = bool(np.isfinite(delta) and pred > 0 and 1 / 1.5 <= ratio <= 1.5)
        draw_rows.append(dict(set=tag, draw=s, nstar_heavy=rec['heavy']['nstar'], nstar_light=rec['light']['nstar'],
                              nstar_log_heavy=rec['heavy']['nstar_log'], nstar_log_light=rec['light']['nstar_log'],
                              qdup_heavy=rec['heavy']['qdup'], qdup_light=rec['light']['qdup'],
                              qdup_med_heavy=rec['heavy']['qdup_median'], qdup_med_light=rec['light']['qdup_median'],
                              delta_nstar=delta, pred=pred, ratio=ratio, draw_pass=ok))

    pooled = {}
    for des in ('heavy', 'light'):
        g = T[T.design == des]
        X = np.log(g.groupby(['model', 'n']).dhat.mean().unstack().loc[use])
        prof = pd.Series({n: pearson(X[n].values, y) for n in X.columns}).sort_index()
        pooled[des] = dict(nstar_log=crossing(prof, log=True), nstar_lin=crossing(prof))
    return prof_rows, draw_rows, pooled

use = list(t1.index[t1.nn1_uni2000 >= 0.10]); allm = list(t1.index)
pr, dr, pooled = analyse(use, 'primary_221')
pr2, dr2, pooled2 = analyse(allm, 'sens_222')
Dd = pd.DataFrame(dr + dr2)

L = json.load(open(os.path.join(RAW, 'wordnet_leaves.json')))['leaves']; par = {r['cls']: set(r['parents']) for r in L}
share = {k: float(np.mean([any(par[a] & par[b] for b in v['cls'] if b != a) for a in v['cls']])) for k, v in DES.items()}
summ = dict(n_networks=len(use), draws=dr, PASS=bool(all(d['draw_pass'] for d in dr)), pooled_paper_convention=pooled,
            sens_222=dict(draws=dr2, PASS=bool(all(d['draw_pass'] for d in dr2)), pooled=pooled2), sibling_share=share)
pd.DataFrame(pr + pr2).to_csv(os.path.join(OUT, 't3_profiles.csv'), index=False)
Dd.to_csv(os.path.join(OUT, 't3_draws.csv'), index=False)
json.dump(summ, open(os.path.join(OUT, 't3_summary.json'), 'w'), indent=1, default=float)
print(Dd.round(3).to_string(index=False)); print(json.dumps(dict(PASS=summ['PASS'], pooled=pooled, sibling_share=share), indent=1))
''',
# ---------------------------------------------------------------- results/analysis/scripts/era_analyze.py
'results/analysis/scripts/era_analyze.py': r'''import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from num_common import M, err_matched
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = err_matched()
pur = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'purity/pur_[0-9]*.csv')], ignore_index=True)
pur = pur[pur.design == 'strat_K100_m20']
X = np.log(pur.groupby(['model', 'n']).dhat.mean().unstack())
V1 = ['densenet121', 'densenet161', 'densenet169', 'mobilenet_v2', 'mobilenet_v3_large', 'shufflenet_v2_x1_0', 'wide_resnet50_2',
      'wide_resnet101_2', 'resnext50_32x4d', 'resnext101_32x8d']
V2 = [m for m in X.index if m.endswith('@v2')]
rng = np.random.default_rng(20260925); rows = []
for lab, names in (('torchvision, first-generation weights (V1)', V1), ('torchvision, modern-recipe weights (V2)', V2)):
    names = [m for m in names if m in X.index]
    for n in (10, 80):
        x = X.loc[names, n].values; y = np.log(E[names].values)
        r = np.corrcoef(x, y)[0, 1]
        bs = [np.corrcoef(x[i], y[i])[0, 1] for i in (rng.integers(0, len(x), len(x)) for _ in range(2000))]
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        rows.append(dict(group=lab, N=len(names), n=n, r=r, lo=lo, hi=hi))
T = pd.DataFrame(rows); T.to_csv(os.path.join(H, 'data/era/era_results.csv'), index=False); print(T.round(3).to_string(index=False))
print('V2 members:', V2)
''',
# ---------------------------------------------------------------- results/analysis/scripts/lmcount_analyze.py
'results/analysis/scripts/lmcount_analyze.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import glob, os
import numpy as np, pandas as pd
from scipy.stats import spearmanr
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MECH = _SUPP_ROOT + '/results/imagenet/'
files = [f for f in glob.glob(MECH + 'traj_csv/zoo/*.csv') if 'smoke' not in f]
Z = pd.concat([pd.read_csv(f) for f in files], ignore_index=True); Z['y'] = np.log(Z.probe_err.clip(1e-3))
G = Z.groupby(['dataset', 'model', 'layer', 'nlayers', 'm', 'n']).agg(dhat=('dhat', 'mean'), y=('y', 'first')).reset_index()
rows = []
for ds in sorted(G.dataset.unique()):
    for m in (5, 20):
        for mdl, g in G[(G.dataset == ds) & (G.m == m)].groupby('model'):
            rs = {}
            for n in (1, 4 * m, 80):
                h = g[g.n == n].sort_values('layer')
                if len(h) >= 4:
                    rs[n] = spearmanr(np.log(h.dhat.values), h.y.values).statistic
            rows.append(dict(dataset=ds, m=m, model=mdl, r1=rs.get(1), r4m=rs.get(4 * m), r80=rs.get(80)))
T = pd.DataFrame(rows); T.to_csv(os.path.join(H, 'data/lmcount/lm_within.csv'), index=False)
for (ds, m), g in T.groupby(['dataset', 'm']):
    inv_lo = (g.r1 < 0).sum(); inv_4m = (g.r4m > 0).sum(); inv_80 = (g.r80 > 0).sum()
    both_4m = ((g.r1 < 0) & (g.r4m > 0)).sum(); both_80 = ((g.r1 < 0) & (g.r80 > 0)).sum()
    print(f'{ds:10s} m={m:2d}: N={len(g)}  class-regime sign inverted (r1<0) {inv_lo};  layout positive at 4m {inv_4m}, at n=80 ({80//m}m) {inv_80};  both at 4m {both_4m}, both at n=80 {both_80}')
''',
# ---------------------------------------------------------------- results/analysis/scripts/ncruns_analyze.py
'results/analysis/scripts/ncruns_analyze.py': r'''import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as ss

HERE = Path(__file__).resolve().parent
E6 = HERE.parent
P = E6.parent
TRAJ = P.parent / "experiments" / "trajectory"
MECH = P / "imagenet"
D = E6 / "data" / "ncruns"
RAW = D / "raw"
PREREG = TRAJ / "PREREG_NC_WITHIN_RUNS.md"
EPOCHS = [16, 24, 32, 48, 64, 80]
GRIDN = [1, 2, 3, 4, 5, 7, 10, 14, 20, 28, 40, 56, 80, 113, 160, 226, 320]

MAC, REP = [], []

def f2(v):
    s = f"{v:+.2f}"
    return "+0.00" if re.fullmatch(r"-0\.00", s) else s

def mac(name, val, src):
    assert re.fullmatch(r"NR[A-Za-z]+", name), name
    assert name not in [m[0] for m in MAC], name
    MAC.append((name, str(val), src))

def say(s=""):
    REP.append(s)

def spear(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return np.nan
    return float(ss.spearmanr(a, b).statistic)

def pear(a, b):
    return float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])

def boot_r(x, y, B=2000, seed=0):
    rng = np.random.default_rng(seed); x = np.asarray(x); y = np.asarray(y); n = len(x); out = []
    for _ in range(B):
        i = rng.integers(0, n, n); out.append(np.corrcoef(x[i], y[i])[0, 1])
    return np.percentile(out, [2.5, 97.5])

ck = pd.read_csv(RAW / "cohort_nc.csv")
dn = pd.read_csv(RAW / "density_nc.csv")
sw = pd.read_csv(TRAJ / "surrogate" / "sweeps.csv")
st = pd.read_csv(TRAJ / "surrogate" / "stats.csv")
dens = pd.read_csv(MECH / "density.csv")
delta = pd.read_csv(MECH / "delta.csv")

swr = sw[(sw["pop"] == "CK") & (sw.kind == "real")]
stc = st[st["pop"] == "CK"].set_index("model")
REC = swr.pivot_table(index=["model", "design"], columns="n", values="id")

hc = []
for _, r in ck.iterrows():
    rec = REC.loc[(r.model, r.design)]
    for n in (1, 10, 80):
        c = f"id_{n}"
        if c in r and not np.isnan(r[c]) and n in rec.index and not np.isnan(rec[n]):
            hc.append({"design": r.design, "n": n, "rel": abs(r[c] / rec[n] - 1)})
hc = pd.DataFrame(hc)
dstrat = dens[dens.draw == "strat"].set_index(["dataset", "arch", "seed", "epoch", "m", "n"]).ID
hd = []
for _, r in dn.iterrows():
    for n in GRIDN:
        c = f"id_{n}"
        k = (r.dataset, r.arch, r.seed, r.epoch, r.m, n)
        if c in r and not np.isnan(r[c]) and k in dstrat.index:
            hd.append({"dataset": r.dataset, "m": r.m, "epoch": r.epoch, "n": n, "rel": abs(r[c] / dstrat.loc[k] - 1)})
hd = pd.DataFrame(hd)
hdr = hd[hd.n.isin([1, 10, 80])]
ok = lambda v: bool(np.median(v) < 1e-4 and v.max() < 1e-3)
HEAD_CK, HEAD_20 = ok(hc.rel.values), ok(hdr.rel.values)
HEAD_20_NO1 = ok(hd[hd.n != 1].rel.values)
dup = pd.read_csv(RAW / "dupcheck.csv")

assert np.allclose(ck.test_err.values, stc.loc[ck.model, "err"].values, atol=1e-9)

_chk = []
for _, r in delta.sample(200, random_state=0).iterrows():
    a = dstrat.loc[(r.dataset, r.arch, r.seed, 100, r.m, r.n)]; b = dstrat.loc[(r.dataset, r.arch, r.seed, 48, r.m, r.n)]
    _chk.append(abs(np.log(a) - np.log(b) - r.delta))
assert max(_chk) < 1e-9, max(_chk)

c20 = ck[ck.design == "m20"].copy(); c5 = ck[ck.design == "m5"].copy()
for c, n in ((c20, (1, 10, 80)), (c5, (1, 3, 20))):
    for q in n:
        c[f"logd_{q}"] = np.log([REC.loc[(mm, dd)][q] for mm, dd in zip(c.model, c.design)])
    c["logNC1"] = np.log(c.NC1); c["logNC2"] = np.log(c.NC2); c["log_err"] = np.log(c.test_err)
out20 = c20[["model", "parent", "run", "epoch", "test_err", "NC1", "NC2", "logNC1", "logNC2", "logd_1", "logd_10", "logd_80",
             "min_eig_ratio"]].sort_values(["parent", "run", "epoch"])
out20.to_csv(D / "cohort_checkpoints_m20.csv", index=False)
c5[["model", "parent", "run", "epoch", "test_err", "NC1", "NC2", "logNC1", "logNC2", "logd_1", "logd_3", "logd_20"]].sort_values(
    ["parent", "run", "epoch"]).to_csv(D / "cohort_checkpoints_m5.csv", index=False)

dn = dn.copy(); dn["logNC1"] = np.log(dn.NC1); dn["logNC2"] = np.log(dn.NC2)
for q in (1, 3, 10, 20, 28, 80, 226):
    dn[f"logd_{q}"] = [np.log(dstrat.loc[(a, b, s, e, m, q)]) if (a, b, s, e, m, q) in dstrat.index else np.nan
                       for a, b, s, e, m in zip(dn.dataset, dn.arch, dn.seed, dn.epoch, dn.m)]
keep = ["dataset", "arch", "seed", "run", "epoch", "test_err", "m", "S", "NC1", "NC2", "logNC1", "logNC2", "min_eig_ratio"] +\
       [f"logd_{q}" for q in (1, 3, 10, 20, 28, 80, 226)]
dn[keep].sort_values(["dataset", "arch", "seed", "m", "epoch"]).to_csv(D / "runs20_checkpoints.csv", index=False)

def within(c, nlo, nhi, mode):
    rows = []
    for (parent, run), g in c.groupby(["parent", "run"]):
        g = g.sort_values("epoch")
        if mode == "fromfirst":
            a1, b1 = g[f"logd_{nlo}"] - g[f"logd_{nlo}"].iloc[0], g.logNC1 - g.logNC1.iloc[0]
            a2, b2 = g[f"logd_{nhi}"] - g[f"logd_{nhi}"].iloc[0], g.logNC2 - g.logNC2.iloc[0]
        else:
            a1, b1 = g[f"logd_{nlo}"].diff().iloc[1:], g.logNC1.diff().iloc[1:]
            a2, b2 = g[f"logd_{nhi}"].diff().iloc[1:], g.logNC2.diff().iloc[1:]
        rows.append({"parent": parent, "run": run, "n_ckpt": len(g), "rho_lo_NC1": spear(a1, b1), "rho_hi_NC2": spear(a2, b2)})
    return pd.DataFrame(rows)

W = within(c20, 10, 80, "fromfirst")
W.to_csv(D / "cohort_within_run.csv", index=False)
NRUN = len(W); NCK = int(len(c20))
med1, med2 = float(W.rho_lo_NC1.median()), float(W.rho_hi_NC2.median())
k1 = int((W.rho_lo_NC1 > 0).sum()); k2 = int((W.rho_hi_NC2 < 0).sum())
need = int(np.ceil(0.75 * NRUN))
C1, C2 = med1 >= 0.7, med2 <= -0.7
C3, C4 = k1 >= need, k2 >= need

def med_bounds(v, good_hi):
    v = np.sort(np.asarray(v, float)); lo = np.concatenate([v, np.full(10, -1.0)]); hi = np.concatenate([v, np.full(10, 1.0)])
    return (float(np.median(lo)), float(np.median(hi)))

b1 = med_bounds(W.rho_lo_NC1, True); b2 = med_bounds(W.rho_hi_NC2, False)
need61 = int(np.ceil(0.75 * 61))

def status61(pass_worst, pass_best):
    return "holds regardless" if pass_worst else ("fails regardless" if not pass_best else "undetermined without the 10 runs")

s61 = {"C1": status61(b1[0] >= 0.7, b1[1] >= 0.7), "C2": status61(b2[1] <= -0.7, b2[0] <= -0.7),
       "C3": status61(k1 >= need61, k1 + 10 >= need61), "C4": status61(k2 >= need61, k2 + 10 >= need61)}

Wc = within(c20, 10, 80, "consecutive")
W5 = within(c5, 3, 20, "fromfirst")
Wc.to_csv(D / "cohort_within_run_consecutive.csv", index=False); W5.to_csv(D / "cohort_within_run_m5.csv", index=False)

def deltas(m, nlo, nhi, data=dn):
    g = data[data.m == m]
    a = g[g.epoch == 48].set_index("run"); b = g[g.epoch == 100].set_index("run")
    t = pd.DataFrame({"dataset": b.dataset, "arch": b.arch, "seed": b.seed,
                      f"dlogd_{nlo}": b[f"logd_{nlo}"] - a[f"logd_{nlo}"], "dlogNC1": b.logNC1 - a.logNC1,
                      f"dlogd_{nhi}": b[f"logd_{nhi}"] - a[f"logd_{nhi}"], "dlogNC2": b.logNC2 - a.logNC2})
    return t.reset_index()

T20 = deltas(20, 10, 80)
T20.to_csv(D / "runs20_deltas_m20.csv", index=False)
assert len(T20) == 20
r1 = pear(T20.dlogd_10, T20.dlogNC1); r2 = pear(T20.dlogd_80, T20.dlogNC2)
C5, C6 = r1 >= 0.6, r2 <= -0.6
S1PASS = all([C1, C2, C3, C4, C5, C6]) and HEAD_CK and HEAD_20
COHORT_FAILS = not all([C1, C2, C3, C4])

sec20 = []
for lab, t, a, b in (("m=20, Spearman", T20, "dlogd_10", "dlogd_80"),):
    sec20.append((lab, spear(t[a], t.dlogNC1), spear(t[b], t.dlogNC2)))
for ds in ("cifar100", "cifar10"):
    t = T20[T20.dataset == ds]; sec20.append((f"m=20, {ds} only (10 runs), Pearson", pear(t.dlogd_10, t.dlogNC1), pear(t.dlogd_80, t.dlogNC2)))
for m, lo, hi in ((5, 3, 20), (50, 28, 226)):
    t = deltas(m, lo, hi); t.to_csv(D / f"runs20_deltas_m{m}.csv", index=False)
    sec20.append((f"m={m} (n={lo}, {hi}), Pearson", pear(t[f"dlogd_{lo}"], t.dlogNC1), pear(t[f"dlogd_{hi}"], t.dlogNC2)))

w14 = []
for run, g in dn[dn.m == 20].groupby("run"):
    g = g.sort_values("epoch")
    w14.append({"run": run, "rho_lo_NC1": spear(g.logd_10, g.logNC1), "rho_hi_NC2": spear(g.logd_80, g.logNC2)})
w14 = pd.DataFrame(w14); w14.to_csv(D / "runs20_within_run_14ckpt.csv", index=False)

dirs = {"d10 falls": int((T20.dlogd_10 < 0).sum()), "NC1 falls": int((T20.dlogNC1 < 0).sum()),
        "d80 rises": int((T20.dlogd_80 > 0).sum()), "NC2 falls": int((T20.dlogNC2 < 0).sum())}

s4 = []
REC20 = REC.xs("m20", level="design"); REC5 = REC.xs("m5", level="design")
for ep in EPOCHS:
    mods = [m for m in stc.index if m.endswith(f"@{ep}")]
    y = np.log(stc.loc[mods, "err"].values)
    x = np.log(REC20.loc[mods, 1].values); xr = REC20.loc[mods, 1].values
    ci = boot_r(x, y)
    row = {"epoch": ep, "N": len(mods), "r_log_n1": pear(x, y), "ci_lo": ci[0], "ci_hi": ci[1],
           "r_raw_n1": pear(xr, y), "spearman_n1": spear(x, y), "r_log_n1_m5": pear(np.log(REC5.loc[mods, 1].values), y)}
    for q in (10, 20, 80):
        row[f"r_log_n{q}"] = pear(np.log(REC20.loc[mods, q].values), y)

    sub = c20[c20.epoch == ep]
    row["r_log_n1_51_stored"] = pear(np.log(sub.id_1.values), np.log(sub.test_err.values))
    row["r_log_n1_51_recorded"] = pear(np.log(REC20.loc[sub.model, 1].values), np.log(sub.test_err.values))
    s4.append(row)
s4 = pd.DataFrame(s4); s4.to_csv(D / "s4_by_epoch.csv", index=False)
curves = []
for ep in EPOCHS:
    mods = [m for m in stc.index if m.endswith(f"@{ep}")]; y = np.log(stc.loc[mods, "err"].values)
    for q in REC20.columns:
        v = REC20.loc[mods, q].values
        if np.isnan(v).any():
            continue
        curves.append({"epoch": ep, "n": q, "n_over_m": q / 20, "r_log": pear(np.log(v), y), "r_raw": pear(v, y)})
pd.DataFrame(curves).to_csv(D / "s4_curves_m20.csv", index=False)
rF = float(s4.loc[s4.epoch == 16, "r_log_n1"].iloc[0]); rL = float(s4.loc[s4.epoch == 80, "r_log_n1"].iloc[0])
S4A, S4B = rF <= 0, rL >= 0.4
S4PASS = S4A and S4B

PASSW = lambda b: "holds" if b else "fails"
say("# neural-collapse statistics within training runs, and the late positive branch")
say()
say(f"Pre-registration: `experiments/trajectory/PREREG_NC_WITHIN_RUNS.md`, frozen Fri Sep 25 12:25:56 BST 2026 "
    f"(output of `date`), before any correlation here was computed. Scripts: `scripts/ncruns_compute.py` (cluster, "
    f"stored features) and `scripts/ncruns_analyze.py` (this report). `fetch.sh` refetches and rebuilds.")
say()
say("## Outcome")
say()
say(f"- **S1: {'PASS' if S1PASS else 'FAIL'}.** On the checkpoint cohort (51 of the 61 runs, those with stored "
    f"features) the NC2 half holds and the NC1 half fails (median within-run rho {f2(med1)} against a bar of +0.70; "
    f"expected sign in {k1} of {NRUN} runs against {need}); both NC1 conditions fail whatever the 10 unanalysed runs "
    f"would show. The 20-run arm meets its bars (r = {f2(r1)} and {f2(r2)}) but its registered head check failed at "
    f"n = 1 (diagnosed below), so by the letter of the pre-registration those two values are reported, not counted; "
    f"the outcome is FAIL either way.")
say(f"- **S4: {'PASS' if S4PASS else 'FAIL'}** (all 61 runs).")
say()
say("## Data")
say()
say("- Features: stored penultimate CIFAR test features, float32, on the cluster at "
    "`<features>/traj/feats_{density,interv,wd}/<run>/eNNN.npy`.")
say(f"- 20 pre-registered runs: `feats_density`, all 14 checkpoints (epochs 0–100) present; e048 and e100 used for "
    f"the criterion. Probe draws: `eval_density.py` (rng 20260917 + m, the five stratified draws).")
say(f"- 61-run cohort (366 checkpoints, epochs 16/24/32/48/64/80): stored features for {NRUN} runs "
    f"({NCK} checkpoints): runs_density (10), runs_intervention (20), runs_wd (21). **The 10 runs in `traj/runs` "
    f"(ResNet-18 and VGG-11, seeds 0–4) have checkpoints but no stored features**; their recorded estimates were "
    f"computed from features extracted on the fly by `surrogate_compute.py` and never saved. Not analysed for S1 "
    f"(stored-features rule). Probe draws: `surrogate_compute.py` (rng 20261005; m = 20 then m = 5; five stratified draws).")
say(f"- log d̂: the recorded values (`surrogate/sweeps.csv`, pop CK, m20, real; `imagenet/density.csv`, "
    f"strat). S4 needs no features and uses all 61 runs.")
say(f"- Head check as registered (d̂₁, d̂₁₀, d̂₈₀ recomputed from the stored features on the same draws against the "
    f"recorded values; bar: median relative difference < 1e-4 and every value < 1e-3):")
say(f"  - cohort: median {hc.rel.median():.1e}, max {hc.rel.max():.1e} ({len(hc)} values): **{'passed' if HEAD_CK else 'FAILED'}**.")
say(f"  - 20 runs: median {hdr.rel.median():.1e}, max {hdr.rel.max():.1e} ({len(hdr)} values): **{'passed' if HEAD_20 else 'FAILED'}**. "
    f"Every value above 1e-3 is at n = 1 ({int(((hdr.rel > 1e-3) & (hdr.n == 1)).sum())} of "
    f"{int((hdr.rel > 1e-3).sum())}), all on CIFAR-100 at m = 20 or 50 (max "
    f"{hdr[(hdr.n == 1) & (hdr.dataset == 'cifar100') & (hdr.m == 50)].rel.max():.1e} at m = 50, "
    f"{hdr[(hdr.n == 1) & (hdr.dataset == 'cifar100') & (hdr.m == 20)].rel.max():.1e} at m = 20). Over every other "
    f"count of the grid the 20-run features agree (median {hd[hd.n != 1].rel.median():.1e}, max {hd[hd.n != 1].rel.max():.1e}; "
    f"at m = 20, n = 10 and 80: max {hd[(hd.m == 20) & hd.n.isin([10, 80])].rel.max():.1e}).")
_d = dup[dup.identical_groups > 0]
say(f"  - Diagnosis (`scripts/ncruns_dupcheck.py`, `raw/dupcheck.csv`): the CIFAR-100 test set contains pixel-identical "
    f"images, and {len(_d)} of the 20-run probe draws hold one identical pair (CIFAR-100: m = 20 draw 2; m = 50, all five "
    f"draws; test images " + " and ".join(sorted({"/".join(map(str, sorted(pair))) for x in _d.ids for pair in eval(x)})) + "). An identical pair's first-neighbour distance is floating-point residue "
    f"(about 1e-13 against a typical 75), so d̂₁ on those draws depends on CPU vs GPU rounding. No cohort draw holds an "
    f"identical pair. The features are the same; the recorded d̂₁ of those CIFAR-100 designs is rounding-dependent "
    f"(not used by S1 or S4, which read d̂₁ only on the cohort draws).")
say(f"- `delta.csv` = log d̂(e100) − log d̂(e48) on the strat draws, verified.")
say(f"- Pseudo-inverse of Σ_B: smallest ratio of the (K−1)th to the largest eigenvalue over all probe draws: cohort "
    f"{ck.min_eig_ratio.min():.1e}, 20 runs {dn.min_eig_ratio.min():.1e} (all K−1 directions well conditioned).")
say()
say("## S1")
say()
say("NC1 = tr(Σ_W Σ_B⁺)/K and NC2 = sample s.d. of the off-diagonal cosines between centred class means (the "
    "`cdcv_val.py` statistic behind `\\RNCEIGHTY`), per probe draw on the probe points, averaged over the draws. "
    "m = 20: n = m/2 = 10, n = 4m = 80.")
say()
say("| criterion | bar | value | on 51 analysed runs | all 61 runs |")
say("|---|---|---|---|---|")
say(f"| C1 median within-run ρ(Δlog d̂₁₀, Δlog NC1) | ≥ +0.70 | {f2(med1)} | {PASSW(C1)} | {s61['C1']} (worst {f2(b1[0])}, best {f2(b1[1])}) |")
say(f"| C2 median within-run ρ(Δlog d̂₈₀, Δlog NC2) | ≤ −0.70 | {f2(med2)} | {PASSW(C2)} | {s61['C2']} (worst {f2(b2[1])}, best {f2(b2[0])}) |")
say(f"| C3 runs with ρ₁ > 0 | ≥ {need} of {NRUN} | {k1} | {PASSW(C3)} | {s61['C3']} (need {need61} of 61) |")
say(f"| C4 runs with ρ₂ < 0 | ≥ {need} of {NRUN} | {k2} | {PASSW(C4)} | {s61['C4']} (need {need61} of 61) |")
say(f"| C5 across 20 runs r(Δlog d̂₁₀, Δlog NC1), e48→e100 | ≥ +0.60 | {f2(r1)} | {PASSW(C5)} | — |")
say(f"| C6 across 20 runs r(Δlog d̂₈₀, Δlog NC2), e48→e100 | ≤ −0.60 | {f2(r2)} | {PASSW(C6)} | — |")
say()
say(f"Within-run ρ quartiles (51 runs): ρ₁ {f2(W.rho_lo_NC1.quantile(.25))} / {f2(med1)} / {f2(W.rho_lo_NC1.quantile(.75))}; "
    f"ρ₂ {f2(W.rho_hi_NC2.quantile(.25))} / {f2(med2)} / {f2(W.rho_hi_NC2.quantile(.75))}. Six checkpoints per run, "
    f"so each ρ takes one of a few values.")
say()
say("By sub-cohort (median ρ₁; median ρ₂; runs with expected sign):")
say()
for p_, g in W.groupby("parent"):
    say(f"- {p_} ({len(g)} runs): {f2(g.rho_lo_NC1.median())}; {f2(g.rho_hi_NC2.median())}; "
        f"{int((g.rho_lo_NC1 > 0).sum())}/{len(g)} and {int((g.rho_hi_NC2 < 0).sum())}/{len(g)}")
say()
say("Secondary, descriptive (registered, no bar):")
say()
say(f"- Consecutive changes (5 increments per run): median ρ₁ {f2(Wc.rho_lo_NC1.median())}, ρ₂ {f2(Wc.rho_hi_NC2.median())}; "
    f"expected sign in {int((Wc.rho_lo_NC1 > 0).sum())} and {int((Wc.rho_hi_NC2 < 0).sum())} of {len(Wc)}.")
say(f"- Cohort at m = 5 (n = 3, 20): median ρ₁ {f2(W5.rho_lo_NC1.median())}, ρ₂ {f2(W5.rho_hi_NC2.median())}; "
    f"expected sign in {int((W5.rho_lo_NC1 > 0).sum())} and {int((W5.rho_hi_NC2 < 0).sum())} of {len(W5)}.")
for p_, g in c20.groupby("parent"):
    a = g.pivot(index="run", columns="epoch", values="logd_10"); b = g.pivot(index="run", columns="epoch", values="logNC1")
    say(f"- {p_}: log NC1 falls from epoch 16 to 80 in {int((b[80] < b[16]).sum())} of {len(b)} runs; log d̂₁₀ falls in "
        f"{int((a[80] < a[16]).sum())}; median log d̂₁₀ by epoch " + ", ".join(f"{e}: {v:.2f}" for e, v in a.median().items()) + ".")
say(f"- 20 runs, within run over 14 checkpoints (epochs 0–100), m = 20: median ρ₁ {f2(w14.rho_lo_NC1.median())}, "
    f"ρ₂ {f2(w14.rho_hi_NC2.median())}; expected sign in {int((w14.rho_lo_NC1 > 0).sum())} and "
    f"{int((w14.rho_hi_NC2 < 0).sum())} of 20.")
for lab, a, b in sec20:
    say(f"- Across 20 runs, {lab}: NC1 {f2(a)}, NC2 {f2(b)}.")
say(f"- Directions, e48→e100, m = 20, of 20 runs: log d̂₁₀ falls in {dirs['d10 falls']}, NC1 falls in {dirs['NC1 falls']}, "
    f"log d̂₈₀ rises in {dirs['d80 rises']}, NC2 falls in {dirs['NC2 falls']}.")
say()
say("Reading: NC1 falls steadily in every analysed run. The estimate at m/2 falls with it in the density runs, but in "
    "the intervention and weight-decay runs it first rises (epochs 16–32) and falls only late, so within those runs its "
    "ranks do not follow NC1. The NC2 relation holds in every analysed run.")
say()
say("## S4")
say()
say("Pearson r across the 61 networks between log d̂₁ (m20 design, five draws averaged, recorded) and log test error "
    "at each stored epoch; bootstrap 95% interval over networks (2000 resamples, seed 0).")
say()
say("| epoch | N | r (log d̂₁, log err) | 95% CI | raw d̂₁ (figure script) | Spearman | m5 design | n=10 | n=20 | n=80 | 51 runs, stored features |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for _, r in s4.iterrows():
    say(f"| {int(r.epoch)} | {int(r.N)} | {f2(r.r_log_n1)} | [{f2(r.ci_lo)}, {f2(r.ci_hi)}] | {f2(r.r_raw_n1)} | "
        f"{f2(r.spearman_n1)} | {f2(r.r_log_n1_m5)} | {f2(r.r_log_n10)} | {f2(r.r_log_n20)} | {f2(r.r_log_n80)} | "
        f"{f2(r.r_log_n1_51_stored)} |")
say()
say(f"Criterion: r ≤ 0 at the earliest epoch (16): {f2(rF)}, {PASSW(S4A)}; r ≥ +0.40 at the last (80): {f2(rL)}, "
    f"{PASSW(S4B)}. **S4 {'PASS' if S4PASS else 'FAIL'}.**")
say()
_e = s4[s4.epoch == 80].iloc[0]
say(f"At epoch 80 the 51 runs with stored features alone give r = {f2(_e.r_log_n1_51_recorded)} (recorded d̂) and "
    f"{f2(_e.r_log_n1_51_stored)} (recomputed from stored features); the 10 runs of `traj/runs` pull the 61-run value to "
    f"{f2(_e.r_log_n1)}. The registered statistic is the 61-run one.")
say()
say("Caveat fixed in advance: the 61 runs are four sub-cohorts sharing recipes and seeds, not independent draws.")
say("Note: the checkpoint panels of the surrogate figure  "
    "correlate raw d̂_n with log error, while the caption says log d̂_n; the raw-d̂ column above is that variant.")
say()
say("## Files")
say()
for f in ("cohort_checkpoints_m20.csv", "cohort_checkpoints_m5.csv", "cohort_within_run.csv",
          "cohort_within_run_consecutive.csv", "cohort_within_run_m5.csv", "runs20_checkpoints.csv",
          "runs20_deltas_m20.csv", "runs20_deltas_m5.csv", "runs20_deltas_m50.csv", "runs20_within_run_14ckpt.csv",
          "s4_by_epoch.csv", "s4_curves_m20.csv", "raw/cohort_nc.csv", "raw/density_nc.csv", "raw/dupcheck.csv"):
    say(f"- `data/ncruns/{f}`")
say("- `numbers/m16_collapse.tex` (macros, prefix NR)")
(D / "REPORT.md").write_text("\n".join(REP) + "\n")

SW_ = "data/ncruns/cohort_within_run.csv (scripts/ncruns_analyze.py; 51 runs with stored features, m=20, epochs 16-80)"
mac("NRSONEOUTCOME", "PASS" if S1PASS else "FAIL", "S1 outcome, PREREG_NC_WITHIN_RUNS.md (51 of 61 cohort runs + 20 runs)")
mac("NRSFOUROUTCOME", "PASS" if S4PASS else "FAIL", "S4 outcome, PREREG_NC_WITHIN_RUNS.md (61 runs)")
mac("NRCKRUNS", NRUN, SW_ + ": runs analysed")
mac("NRCKCKPT", NCK, SW_ + ": checkpoints analysed")
mac("NRCKMISSING", 61 - NRUN, "runs of the 61-run cohort without stored features (traj/runs, p10)")
mac("NRCKMEDNCONE", f2(med1), SW_ + ": median within-run Spearman rho(change log dhat_10, change log NC1); bar >= +0.70")
mac("NRCKMEDNCTWO", f2(med2), SW_ + ": median within-run Spearman rho(change log dhat_80, change log NC2); bar <= -0.70")
mac("NRCKSIGNNCONE", k1, SW_ + f": runs with rho_1 > 0 (bar {need} of {NRUN})")
mac("NRCKSIGNNCTWO", k2, SW_ + f": runs with rho_2 < 0 (bar {need} of {NRUN})")
mac("NRCKCONSNCONE", f2(Wc.rho_lo_NC1.median()), "data/ncruns/cohort_within_run_consecutive.csv: median rho_1, consecutive changes (secondary)")
mac("NRCKCONSNCTWO", f2(Wc.rho_hi_NC2.median()), "data/ncruns/cohort_within_run_consecutive.csv: median rho_2, consecutive changes (secondary)")
S20 = "data/ncruns/runs20_deltas_m20.csv (scripts/ncruns_analyze.py; 20 pre-registered runs, e48->e100, m=20)"
mac("NRTWRNCONE", f2(r1), S20 + ": Pearson r(Delta log dhat_10, Delta log NC1) across 20 runs; bar >= +0.60; reported, not counted (registered head check failed at n=1, duplicate CIFAR-100 test images)")
mac("NRTWRNCTWO", f2(r2), S20 + ": Pearson r(Delta log dhat_80, Delta log NC2) across 20 runs; bar <= -0.60; reported, not counted (registered head check failed at n=1, duplicate CIFAR-100 test images)")
mac("NRTWWITHINNCONE", f2(w14.rho_lo_NC1.median()), "data/ncruns/runs20_within_run_14ckpt.csv: median within-run rho_1 over 14 checkpoints (secondary)")
mac("NRTWWITHINNCTWO", f2(w14.rho_hi_NC2.median()), "data/ncruns/runs20_within_run_14ckpt.csv: median within-run rho_2 over 14 checkpoints (secondary)")
S4S = "data/ncruns/s4_by_epoch.csv (scripts/ncruns_analyze.py; 61 runs, m=20, Pearson r(log dhat_1, log test err))"
EW = {16: "SIXTEEN", 24: "TWENTYFOUR", 32: "THIRTYTWO", 48: "FORTYEIGHT", 64: "SIXTYFOUR", 80: "EIGHTY"}
for _, r in s4.iterrows():
    mac(f"NRSFOURR{EW[int(r.epoch)]}", f2(r.r_log_n1), S4S + f": epoch {int(r.epoch)}")
    mac(f"NRSFOURRAW{EW[int(r.epoch)]}", f2(r.r_raw_n1), S4S + f": epoch {int(r.epoch)}, raw dhat_1 (figure-script variant)")
    mac(f"NRSFOURCI{EW[int(r.epoch)]}", f"[{f2(r.ci_lo)},{f2(r.ci_hi)}]", S4S + f": epoch {int(r.epoch)}, bootstrap 95% CI")
_e80 = s4[s4.epoch == 80].iloc[0]
S4B_ = "data/ncruns/s4_by_epoch.csv (scripts/ncruns_analyze.py; m=20, epoch 80, Pearson r(log dhat_n, log test err))"
mac("NRSFOURNTENEIGHTY", f2(_e80.r_log_n10), S4B_ + ": 61 runs, n = 10 (secondary)")
mac("NRSFOURNEIGHTYEIGHTY", f2(_e80.r_log_n80), S4B_ + ": 61 runs, n = 80 (secondary)")
mac("NRSFOURFIFTYONEEIGHTY", f2(_e80.r_log_n1_51_recorded), S4B_ + ": n = 1, the 51 runs with stored features only (secondary; recorded dhat, same to 2 dp from stored features)")
for p_, g in W.groupby("parent"):
    tg = {"runs_density": "DENS", "runs_intervention": "INTERV", "runs_wd": "WD"}[p_]
    mac(f"NRCKMEDNCONE{tg}", f2(g.rho_lo_NC1.median()), SW_ + f": median rho_1, {p_} ({len(g)} runs)")
    mac(f"NRCKSIGNNCONE{tg}", int((g.rho_lo_NC1 > 0).sum()), SW_ + f": runs with rho_1 > 0, {p_} (of {len(g)})")
lines = ["% Generated by scripts/ncruns_analyze.py (PREREG_NC_WITHIN_RUNS.md frozen 2026-09-25 12:25:56 BST).",
         "% Two decimals; each macro commented with its source."]
lines += [f"\\newcommand{{\\{n}}}{{{v}}} % {s}" for n, v, s in MAC]
(E6 / "numbers" / "m16_collapse.tex").write_text("\n".join(lines) + "\n")
print("\n".join(REP))
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_cohorts.py
'results/analysis/scripts/num_cohorts.py': r'''import glob, os
import numpy as np, pandas as pd
from num_common import M, X, DATA, err_matched, err_first, lineage_map, cor

lm = lineage_map()
fa = pd.read_csv(M + 'fourarm.csv'); fa = fa[(fa.design == 'published') & (fa.arm == 'A')]
fs = pd.read_csv(M + 'fam_sweeps.csv'); fs = fs[fs.design == 'published']
YP = np.log(pd.concat([fa.groupby(['model', 'n']).id.mean().unstack(), fs.groupby(['model', 'n']).id.mean().unstack()]))
assert len(YP) == 222 and set(YP.index) == set(lm.index)
pur = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'purity/pur_[0-9]*.csv')], ignore_index=True)
YS = np.log(pur[pur.design == 'strat_K100_m20'].groupby(['model', 'n']).dhat.mean().unstack())
x3 = pd.read_csv(X + 'original14_stratified/x3_pernet.csv')
hd = pd.read_csv(X + 'original14_stratified/x3_headcheck.csv').set_index('model').pub_err5
orig10 = ['alexnet', 'vgg11', 'vgg13', 'vgg16', 'vgg19', 'resnet18', 'resnet34', 'resnet50', 'resnet101', 'resnet152']
alias5 = [f'resnet{k}.tv_in1k' for k in (18, 34, 50, 101, 152)]

def within(x, y, g):
    d = pd.DataFrame(dict(x=x, y=y, g=g)); c = d.g.map(d.g.value_counts()); d = d[c >= 3]
    return cor(d.x - d.groupby('g').x.transform('mean'), d.y - d.groupby('g').y.transform('mean')), len(d), d.g.nunique()

Z = lm.zoo
COH = [('torchvision zoo', Z.index[Z == 'TV']), ('timm zoo', Z.index[Z == 'TIMM']),
       ('ResNet-50 recipes', Z.index[Z == 'R50']), ('held-out timm zoo', Z.index[Z == 'NP']),
       ('ResNet-101/152 recipes', lm.index[lm.famsub == 'deep']), ('ResNet-18/34 recipes', lm.index[lm.famsub == 'basic']),
       ('main zoo', Z.index[Z.isin(['TV', 'TIMM', 'R50'])]), ('pooled 178', Z.index[Z.isin(['TV', 'TIMM', 'NP'])]),
       ('all 222', lm.index), ('other 207', [c for c in lm.index if c not in orig10 + alias5])]
rows = []
for src, E in (('matched', err_matched()), ('first_row', err_first())):
    for name, idx in COH:
        idx = list(idx); y = np.log(E[idx]).values
        o = dict(err=src, cohort=name, N=len(idx), pub_r1=cor(YP.loc[idx, 1], y), pub_r80=cor(YP.loc[idx, 80], y),
                 str_r10=cor(YS.loc[idx, 10], y), str_r80=cor(YS.loc[idx, 80], y))
        if 'recipes' in name and name != 'ResNet-50 recipes':
            prof = {n: cor(YP.loc[idx, n], y) for n in YP.columns if n >= 30}
            nmin = min(prof, key=prof.get); o['pub_min_from30'] = prof[nmin]; o['pub_min_from30_n'] = nmin
        rows.append(o)
    for name, idx in (('within lineage, pooled 178', Z.index[Z.isin(['TV', 'TIMM', 'NP'])]), ('within lineage, all 222', lm.index)):
        idx = list(idx); y = np.log(E[idx]).values; g = lm.lineage[idx].values
        r1, N, G = within(YP.loc[idx, 1].values, y, g); r80, *_ = within(YP.loc[idx, 80].values, y, g)
        s10, *_ = within(YS.loc[idx, 10].values, y, g); s80, *_ = within(YS.loc[idx, 80].values, y, g)
        rows.append(dict(err=src, cohort=name, N=N, lineages=G, pub_r1=r1, pub_r80=r80, str_r10=s10, str_r80=s80))
    for des, cols in (('published', (1, 80)), ('strat_K100_m20', (10, 80))):
        p = x3[x3.design == des].pivot(index='model', columns='n', values='ly'); y = np.log(hd[p.index]).values
        key = ('pub_r1', 'pub_r80') if des == 'published' else ('str_r10', 'str_r80')
        if des == 'published':
            o = dict(err=src, cohort='original 14', N=len(p))
        o[key[0]] = cor(p[cols[0]], y); o[key[1]] = cor(p[cols[1]], y)
    rows.append(o)
C = pd.DataFrame(rows)
C.to_csv(os.path.join(DATA, 'cohorts.csv'), index=False, float_format='%.4f')
pd.set_option('display.width', 250)
print(C.round(3).to_string(index=False))
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_confounds.py
'results/analysis/scripts/num_confounds.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import glob, json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
P = _SUPP_ROOT + '/results/'
M = P + 'imagenet/'
X = P + 'confirmatory/'
R = _SUPP_ROOT + '/experiments/ansuini_support/results/'
import sys
from num_common import DATA, err_matched, err_first
ERRSRC = sys.argv[1] if len(sys.argv) > 1 else 'matched'
OUT = os.path.join(DATA, f'posthoc_confounds_{ERRSRC}.csv')
rows = []

def rec(block, cohort, stat, n, value, lo=np.nan, hi=np.nan, N=np.nan, G=np.nan):
    rows.append(dict(block=block, cohort=cohort, stat=stat, n=n, value=value, ci_lo=lo, ci_hi=hi, N=N, G=G))

def pear(a, b):
    a = np.asarray(a, float) - np.mean(a); b = np.asarray(b, float) - np.mean(b)
    return float(a @ b / np.sqrt((a @ a) * (b @ b)))

def resid(v, z):
    Z = np.column_stack([np.ones(len(v)), z])
    beta, *_ = np.linalg.lstsq(Z, v, rcond=None)
    return v - Z @ beta

def partial(x, y, z):
    return pear(resid(x, z), resid(y, z))

def demean(v, g):
    v = np.asarray(v, float).copy()
    for k in np.unique(g):
        s = g == k; v[s] -= v[s].mean()
    return v

def within(x, y, g, z=None):
    xd, yd = demean(x, g), demean(y, g)
    if z is None:
        return pear(xd, yd)
    return partial(xd, yd, demean(z, g))

def cboot(fn, g, nboot=2000, seed=0):
    rng = np.random.default_rng(seed); labs = np.unique(g); idx = {k: np.where(g == k)[0] for k in labs}
    vals = []
    for _ in range(nboot):
        pick = rng.choice(labs, len(labs), replace=True)
        ii = np.concatenate([idx[k] for k in pick])

        gg = np.concatenate([np.full(len(idx[k]), j) for j, k in enumerate(pick)])
        try:
            vals.append(fn(ii, gg))
        except Exception:
            pass
    vals = np.array(vals); vals = vals[np.isfinite(vals)]
    return np.percentile(vals, 2.5), np.percentile(vals, 97.5)

lm = pd.read_csv(X + 'primary_confirmatory/lineage_map.csv').set_index('model')
amb = pd.read_csv(M + 'ambient_ref_222.csv').groupby('model').D.first()
fbD = pd.read_csv(M + 'fam_baselines.csv').set_index('model').D
Dmap = pd.concat([amb, fbD]); Dmap = Dmap[~Dmap.index.duplicated()]

tverr = pd.Series({d['model']: d['published_err5'] for d in json.load(open(R + 'cohorts/networks.json'))})
fa = pd.read_csv(M + 'fourarm.csv'); p = fa[(fa.design == 'published') & (fa.arm == 'A')].copy()
X1 = np.log(p.groupby(['model', 'n']).id.mean().unstack()[[1, 80]])
fs = pd.read_csv(M + 'fam_sweeps.csv'); fs = fs[fs.design == 'published']
X_two = np.log(fs.groupby(['model', 'n']).id.mean().unstack()[[1, 80]])
XU = pd.concat([X1, X_two])
A = lm.reindex(XU.index).copy()
A['y'] = np.log(A.err) if ERRSRC == 'first_row' else np.log(err_matched().reindex(A.index).values); A['logD'] = np.log(Dmap.reindex(A.index).values.astype(float))
A['x1'] = XU[1]; A['x80'] = XU[80]
assert A[['y', 'logD', 'x1', 'x80']].notna().all().all(), A[A[['y', 'logD']].isna().any(axis=1)]
extra_tags = ('in21k', 'in22k', 'in12k', 'ig1b', 'yfcc', 'ssl', 'swsl', 'laion', 'clip', 'jft')
A['extra'] = [any(t in m for t in extra_tags) for m in A.index]
rec('A5', '222', 'n_extra_pretraining_tag', np.nan, int(A.extra.sum()), N=len(A))
rec('A5', '178', 'n_extra_pretraining_tag', np.nan, int(A[A.zoo.isin(['TV', 'TIMM', 'NP'])].extra.sum()))

for name, sub in (('178', A[A.zoo.isin(['TV', 'TIMM', 'NP'])]), ('222', A)):
    y = sub.y.values; z = sub.logD.values; g = sub.lineage.values
    rec('A1', name, 'r(logD, y)', np.nan, pear(z, y), N=len(sub))
    for n in (1, 80):
        x = sub[f'x{n}'].values
        rec('A1', name, 'r(logD, x)', n, pear(z, x), N=len(sub))
        rec('A1', name, 'raw r', n, pear(x, y), N=len(sub), G=len(np.unique(g)))
        lo, hi = cboot(lambda ii, gg: partial(x[ii], y[ii], z[ii]), g, seed=11 + n)
        rec('A1', name, 'partial r | logD', n, partial(x, y, z), lo, hi, N=len(sub), G=len(np.unique(g)))
    cnt = sub.lineage.value_counts(); keep = sub.lineage.isin(cnt[cnt >= 3].index)
    w = sub[keep]; y = w.y.values; z = w.logD.values; g = w.lineage.values
    for n in (1, 80):
        x = w[f'x{n}'].values
        lo, hi = cboot(lambda ii, gg: within(x[ii], y[ii], gg), g, seed=21 + n)
        rec('A2', name, 'within-lineage r', n, within(x, y, g), lo, hi, N=len(w), G=len(np.unique(g)))
        lo, hi = cboot(lambda ii, gg: within(x[ii], y[ii], gg, z[ii]), g, seed=31 + n)
        rec('A2', name, 'within-lineage partial r | logD', n, within(x, y, g, z), lo, hi, N=len(w),
            G=len(np.unique(g)))
    rec('A2', name, 'within-lineage sd(logD)', np.nan, float(np.std(demean(z, g))), N=len(w))

for Dv, sub in A.groupby(Dmap.reindex(A.index).values):
    if len(sub) >= 10:
        for n in (1, 80):
            rec('A4', f'D={int(Dv)}', 'raw r', n, pear(sub[f'x{n}'], sub.y), N=len(sub), G=sub.lineage.nunique())

err = err_first() if ERRSRC == 'first_row' else err_matched()
cen = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'mech/cen_*.csv')], ignore_index=True)
C = cen.groupby(['model', 'n']).agg(dhat=('dhat', 'mean'), dhat0=('dhat0', 'mean'), P=('P_n', 'mean')).reset_index()
san = pd.read_csv(X + 'blur_intervention/sanity.csv').drop_duplicates('model').set_index('model')
nets = sorted(C.model.unique())
B = pd.DataFrame(index=nets)
B['y'] = np.log(err.reindex(nets).values)
B['ncm'] = np.log(1 - san.ncm_acc.reindex(nets).values)
B['nn1'] = np.log(1 - C[C.n == 1].set_index('model').P.reindex(nets).values)
B['logD'] = np.log(Dmap.reindex(nets).values.astype(float))
B['lineage'] = lm.lineage.reindex(nets).values
for n in (20, 40, 80):
    s = C[C.n == n].set_index('model')
    B[f'c{n}'] = np.log(s.dhat0.reindex(nets).values); B[f'd{n}'] = np.log(s.dhat.reindex(nets).values)
assert B.notna().all().all(), B[B.isna().any(axis=1)]
rec('B0', '222', 'r(log NCM err, y)', np.nan, pear(B.ncm, B.y), N=len(B))
rec('B0', '222', 'r(log 1-NN err, y)', np.nan, pear(B.nn1, B.y), N=len(B))
cnt = B.lineage.value_counts(); W = B[B.lineage.isin(cnt[cnt >= 3].index)]
g = W.lineage.values
for n in (20, 40, 80):
    rec('B0', '127/18', 'check within-lineage r centroid-only', n, within(W[f'c{n}'].values, W.y.values, g),
        N=len(W), G=len(np.unique(g)))
for tag, col in (('centroid-only', 'c80'), ('measured', 'd80')):
    x = B[col].values; y = B.y.values; gl = B.lineage.values
    rec('B1', '222', f'raw r {tag}', 80, pear(x, y), N=len(B))
    for zname in ('ncm', 'nn1', 'logD'):
        z = B[zname].values
        lo, hi = cboot(lambda ii, gg: partial(x[ii], y[ii], z[ii]), gl, seed=41)
        rec('B1', '222', f'partial r {tag} | {zname}', 80, partial(x, y, z), lo, hi, N=len(B),
            G=len(np.unique(gl)))
    x = W[col].values; y = W.y.values
    lo, hi = cboot(lambda ii, gg: within(x[ii], y[ii], gg), g, seed=51)
    rec('B2', '127/18', f'within-lineage r {tag}', 80, within(x, y, g), lo, hi, N=len(W), G=len(np.unique(g)))
    for zname in ('ncm', 'nn1', 'logD'):
        z = W[zname].values
        lo, hi = cboot(lambda ii, gg: within(x[ii], y[ii], gg, z[ii]), g, seed=61)
        rec('B2', '127/18', f'within-lineage partial r {tag} | {zname}', 80, within(x, y, g, z), lo, hi,
            N=len(W), G=len(np.unique(g)))
rec('B0', '222', 'r(log NCM err, centroid-only 4m)', 80, pear(B.ncm, B.c80), N=len(B))
rec('B0', '222', 'r(log 1-NN err, centroid-only 4m)', 80, pear(B.nn1, B.c80), N=len(B))

df = pd.DataFrame(rows)
df.to_csv(OUT, index=False, float_format='%.4f')
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 200)
print(df.to_string(index=False, float_format=lambda v: f'{v:+.3f}'))
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_emit.py
'results/analysis/scripts/num_emit.py': r"""import json, os, re
import numpy as np, pandas as pd
from num_common import DATA, E4

MAC = []
def f2(v, d=2):
    s = f'{v:+.{d}f}'
    return s.replace('-0.00', '+0.00') if re.fullmatch(r'-0\.0+', s) else s
def ci(lo, hi, d=2): return f'[{f2(lo, d)},{f2(hi, d)}]'
def mac(name, val, src):
    assert re.fullmatch(r'EF[A-Za-z]+', name), name
    MAC.append((name, str(val), src))

pl = json.load(open(os.path.join(DATA, 'plateau_check.json')))
u = pl['uniform']; um = u['errors']['matched']
S1 = 'data/plateau_check.json (scripts/num_plateau.py; published design, fourarm.csv arm A, 178 = TV+TIMM+NP)'
mac('EFPLATN', u['N'], S1)
mac('EFPLATMID', u['flattest_in_15_to_70'], S1 + ': flattest adjacent grid pair within ranks 15-70')
mac('EFPLATLOW', u['flattest_at_rank_1_2'], S1 + ': flattest pair = ranks 1 and 2')
mac('EFPLATABOVEM', u['flattest_left_ge_2_i_e_n_over_m_ge_1_with_m_2'], S1 + ': flattest pair starts at n >= 2 = N/K (n/m >= 1)')
mac('EFPLATABOVEOWN', u['flattest_left_ge_3_i_e_above_own_class_of_3'], S1 + ': flattest pair starts at n >= 3 (a query\'s own class holds about three)')
mac('EFPLATMEDRANK', int(u['flattest_left_rank_median']), S1 + ': median left rank of the flattest pair')
mac('EFPLATR', f2(um['r_at_flattest']), S1 + ': r(log dhat at flattest pair, log err5_matched); identical with branch errors')
for z, nm in (('TV', 'TV'), ('TIMM', 'TIMM'), ('NP', 'NP')):
    mac(f'EFPLATR{nm}', f2(um['r_at_flattest_by_zoo'][z]), S1 + f': same, {z} only')
mac('EFPLATRMAX', f2(um['r_at_max']), S1 + ': r at each profile maximum')
mac('EFPLATMAXRANK', int(u['max_rank_median']), S1 + ': median rank of the maximum')
mp = u['median_profile']
mac('EFPLATPROFONE', f"{mp['dhat_at_1']:.0f}", S1 + ': median profile dhat at rank 1 (10.25)')
mac('EFPLATPROFMAX', f"{mp['dhat_max']:.0f}", S1 + f": median profile maximum (42.3, at rank {mp['rank_of_max']})")
DES = [('one_per_class', 'ONE'), ('two_per_class', 'TWO'), ('four_per_class', 'FOUR'), ('K50_m20', 'KF'), ('strat_K100_m20', 'KH')]
S1b = 'data/plateau_check.json fixed_size (purity/pur_*.csv + mech/purK_*.csv, 222 networks, err5_matched)'
for des, nm in DES:
    o = pl['fixed_size'][des]
    r = o['flattest_left_ratio_median']
    mac(f'EFPLATNM{nm}', f'{r:g}', S1b + f': {des}, median n/m at the flattest pair')
    mac(f'EFPLATSHARE{nm}', f"{100 * o['share_flattest_at_or_above_m']:.0f}", S1b + f': {des}, % of networks with flattest pair at n >= m')
    mac(f'EFPLATR{nm}', f2(o['r_at_flattest_matched']), S1b + f": {des}, r at flattest pair (first-row errors {f2(o['r_at_flattest_first_row'], 3)})")
    mac(f'EFPLATRMAX{nm}', f2(o['r_at_max_matched']), S1b + f": {des}, r at maximum (first-row {f2(o['r_at_max_first_row'], 3)})")

sc = pd.read_csv(os.path.join(DATA, 'scorecard_full_matched.csv'))
scf = pd.read_csv(os.path.join(DATA, 'scorecard_full_first_row.csv'))
GN = {'torchvision': ('TV', 'TV'), 'timm': ('TIMM', 'TIMM'), 'timm, held out': ('NP', 'NP'),
      'within lineage': ('within-lineage pool (lineage bootstrap)', 'WL'), 'ResNet-101/152 recipes': ('FAM deep', 'DEEP'),
      'ResNet-18/34 recipes': ('FAM basic', 'BASIC'), 'ResNet-50 recipes': ('ResNet-50 recipes', 'RF'),
      'original 14': ('original fourteen', 'ORIG'), 'CIFAR-100 weight decay': ('CIFAR-100 weight-decay sweep', 'WD'),
      'CIFAR-100 label smoothing': ('CIFAR-100 label-smoothing + weight-decay sweep', 'LS')}
VERD = {'flips': 'flips', 'keeps sign': 'keeps sign', 'unresolved': 'unresolved (an interval touches zero)'}
out = []
S2 = 'data/scorecard_full_matched.csv (scripts/num_scorecard.py = the scorecard script with err5_matched)'
for _, r in sc.iterrows():
    g, nm = GN[r.cohort]
    out.append(dict(group=g, N=int(r.N), r_half=round(r.r10, 3), lo_half=round(r.lo10, 3), hi_half=round(r.hi10, 3),
                    r_4m=round(r.r80, 3), lo_4m=round(r.lo80, 3), hi_4m=round(r.hi80, 3), verdict=VERD[r.verdict]))
    mac(f'EFSC{nm}N', int(r.N), S2)
    mac(f'EFSC{nm}HALF', f2(r.r10), S2 + ': r at n = m/2 = 10')
    mac(f'EFSC{nm}HALFCI', ci(r.lo10, r.hi10), S2 + ': 95% bootstrap interval at m/2')
    mac(f'EFSC{nm}FOURM', f2(r.r80), S2 + ': r at n = 4m = 80')
    mac(f'EFSC{nm}FOURMCI', ci(r.lo80, r.hi80), S2 + ': 95% bootstrap interval at 4m')
    mac(f'EFSC{nm}VERDICT', r.verdict, S2 + f': verdict (first-row errors: {scf.set_index("cohort").verdict[r.cohort]})')
pd.DataFrame(out).to_csv(os.path.join(DATA, 'scorecard.csv'), index=False)
vc = sc.verdict.value_counts()
mac('EFSCFLIPS', int(vc.get('flips', 0)), S2 + ': groups that flip (of 10)')
mac('EFSCKEEPS', int(vc.get('keeps sign', 0)), S2 + ': groups that keep sign')
mac('EFSCUNRES', int(vc.get('unresolved', 0)), S2 + ': groups unresolved')

nc = pd.read_csv(os.path.join(DATA, 'nc_metrics_matched.csv')).set_index('stat')
S3 = 'data/nc_metrics_matched.csv (scripts/num_ncstats.py = the collapse-metrics script with err5_matched; 127 networks, 18 lineages, K=100 m=20, lineage bootstrap B=2000)'
mac('EFNCN', 127, S3); mac('EFNCLIN', 18, S3)
for st, nm in (('cen_m', 'CENM'), ('cen_2m', 'CENTWOM'), ('cen_4m', 'CEN')):
    mac(f'EFNC{nm}', f2(nc.within_r[st]), S3 + f': within-lineage r, centroid-only {st}')
mac('EFNCCENCI', ci(nc.lo['cen_4m'], nc.hi['cen_4m']), S3 + ': interval, centroid-only 4m')
for st, nm in (('log_tight', 'TIGHT'), ('log_cent_cv', 'DIST'), ('log_norm_cv', 'NORM')):
    mac(f'EFNC{nm}', f2(nc.within_r[st]), S3 + f': within-lineage r, {st}')
    mac(f'EFNC{nm}CI', ci(nc.lo[st], nc.hi[st]), S3 + f': interval, {st}')
    mac(f'EFNCDIFF{nm}', f2(nc.absdiff_cen4m_minus_this[st]), S3 + f': paired |r_cen4m| - |r_{st}|')
    mac(f'EFNCDIFF{nm}CI', ci(nc.absdiff_lo[st], nc.absdiff_hi[st]), S3 + f': paired interval (excludes zero: {nc.absdiff_lo[st] > 0 or nc.absdiff_hi[st] < 0})')

pc = pd.read_csv(os.path.join(DATA, 'posthoc_confounds_matched.csv'))
S4 = 'data/posthoc_confounds_matched.csv (scripts/num_confounds.py = the confounds script with err5_matched; K=100 m=20, n=80)'
def g(block, cohort, stat):
    r = pc[(pc.block == block) & (pc.cohort == cohort) & (pc.stat == stat)]; assert len(r) == 1, stat; return r.iloc[0]
r = g('B1', '222', 'raw r centroid-only'); mac('EFPCRAW', f2(r.value), S4 + ': B1 all 222, raw')
for z, nm in (('ncm', 'NCM'), ('nn1', 'NN')):
    r = g('B1', '222', f'partial r centroid-only | {z}'); mac(f'EFPC{nm}', f2(r.value), S4 + f': B1 all 222, partial | log {z} error')
    mac(f'EFPC{nm}CI', ci(r.ci_lo, r.ci_hi), S4 + ': lineage-clustered 2,000-resample interval')
r = g('B2', '127/18', 'within-lineage r centroid-only'); mac('EFPCWRAW', f2(r.value), S4 + ': B2 within lineages (127/18), raw')
mac('EFPCWRAWCI', ci(r.ci_lo, r.ci_hi), S4 + ': interval')
for z, nm in (('ncm', 'NCM'), ('nn1', 'NN')):
    r = g('B2', '127/18', f'within-lineage partial r centroid-only | {z}'); mac(f'EFPCW{nm}', f2(r.value), S4 + f': B2 within lineages, partial | log {z} error')
    mac(f'EFPCW{nm}CI', ci(r.ci_lo, r.ci_hi), S4 + ': interval')
mac('EFPCNCMERR', f2(g('B0', '222', 'r(log NCM err, y)').value), S4 + ': r(log NCM error, log top-5 error), 222')
mac('EFPCNNERR', f2(g('B0', '222', 'r(log 1-NN err, y)').value), S4 + ': r(log 1-NN error on the probe, log top-5 error), 222')

pw = json.load(open(os.path.join(DATA, 'power14.json')))['matched']
S5 = 'data/power14.json matched (scripts/num_power14.py = the reviewer-checks script power_14 with err5_matched)'
mac('EFPOWPOOL', pw['pool'], S5 + ': 222 - 8 weight copies - 10 original networks')
mac('EFPOWGROUPS', '2{,}000', S5)
mac('EFPOWFLIP', f"{100 * pw['share']['flips']:.0f}", S5 + f": % flip ({pw['share']['flips']:.4f})")
mac('EFPOWUNRES', f"{100 * pw['share']['unresolved']:.0f}", S5 + f": % unresolved ({pw['share']['unresolved']:.4f})")
mac('EFPOWKEEP', f"{100 * pw['share']['keeps sign']:.0f}", S5 + ': % keep sign')
mac('EFPOWMED', f2(pw['median_r80']), S5 + f": median r at 4m ({pw['median_r80']:.4f})")
mac('EFPOWMAX', f2(pw['max_r80']), S5 + f": maximum r at 4m ({pw['max_r80']:.4f})")

lmr = json.load(open(os.path.join(DATA, 'lm_readouts_clinc.json')))['clinc150']
S6 = 'data/lm_readouts_clinc.json (scripts/num_lm_readouts.py; traj_csv/zoo/*.csv, clinc150, m=20, 3 draws)'
mac('EFLMRES', f"{lmr['res_vs_measured_n1_all_units']:+.3f}", S6 + ': r(log dhat_1, residual-only z_res at n=1) over all model-layer units = LZCRESFULL')
mac('EFLMRESUNITS', lmr['units_n1'], S6 + ': model-layer units (26 models, all layers)')
mac('EFLMCEN', f"{lmr['cen_vs_measured_n60_last_layer']:+.3f}", S6 + ': r(log dhat_60, log centroid-only dhat0_60), last layer across models = LZCCENFULLLASTSIXTY')
mac('EFLMCENUNITS', lmr['units_last'], S6 + ': last-layer units (models)')
mac('EFLMRESLAST', f"{lmr['res_vs_measured_n1_last_layer']:+.2f}", S6 + ': residual-only vs measured at n=1, last layer only (26)')
mac('EFLMCENALL', f"{lmr['cen_vs_measured_n60_all_units']:+.2f}", S6 + ': centroid-only vs measured at n=60, all units')

co = pd.read_csv(os.path.join(DATA, 'cohorts.csv')); com = co[co.err == 'matched'].set_index('cohort')
S7 = 'data/cohorts.csv matched (scripts/num_cohorts.py)'
for c, nm in (('ResNet-50 recipes', 'RF'), ('all 222', 'ALL'), ('other 207', 'OTHER'), ('main zoo', 'MAIN'),
              ('within lineage, all 222', 'WLALL')):
    mac(f'EFCO{nm}ONE', f2(com.pub_r1[c]), S7 + f': {c}, published design n=1')
    mac(f'EFCO{nm}EIGHTY', f2(com.pub_r80[c]), S7 + f': {c}, published design n=80')
mac('EFCOORIGONE', f2(com.pub_r1['original 14']), S7 + ': original 14, published design, fourarm draws (per-network draws)')
mac('EFCOORIGEIGHTY', f2(com.pub_r80['original 14']), S7 + ': original 14, n=80 (bridge draws give +0.39, BRIDGEVALFOURTEENEIGHTY)')
mac('EFCODEEPMIN', f2(com.pub_min_from30['ResNet-101/152 recipes']), S7 + f": FAM deep, most negative from n=30 on (n={int(com.pub_min_from30_n['ResNet-101/152 recipes'])})")
mac('EFCOBASICMIN', f2(com.pub_min_from30['ResNet-18/34 recipes']), S7 + f": FAM basic, most negative from n=30 on (n={int(com.pub_min_from30_n['ResNet-18/34 recipes'])})")
mac('EFIQRHOLMP', '0.07', 'errors/NUMBERS.md NWIQRTIMMR row: TIMM IQR negative branch with 224-px errors, Holm family (72 timm + 16 R50) p_Holm 0.07 (not recomputed here)')

existing = set()
names = [m[0] for m in MAC]
assert len(names) == len(set(names)), 'duplicate EF name'
assert not (set(names) & existing), set(names) & existing
with open(os.path.join(E4, 'numbers', 'm13_confounds.tex'), 'w') as fh:
    fh.write('% numbers imported from earlier checks, recomputed\n'
             '% (224-px matched top-5 errors, P/errors/err_audited.csv err5_matched; the 222 head-checked networks;\n'
             '% lineage map P/confirmatory/primary_confirmatory/lineage_map.csv).  Generated by scripts/num_emit.py.\n'
             '% Paths below are relative to E4/.  Letters-only names, prefix EF; none clashes with numbers/*.tex.\n')
    for n, v, s in MAC:
        fh.write(f'\\newcommand{{\\{n}}}{{{v}}} % {s}\n')
print(len(MAC), 'macros')

cof = co[co.err == 'first_row'].set_index('cohort')
scm = sc.set_index('cohort')
def pr(c): return f'${f2(com.pub_r1[c])}\\to{f2(com.pub_r80[c])}$'
def st(c): return f'${f2(com.str_r10[c])}\\to{f2(com.str_r80[c])}$'
def sts(c): return f'${f2(scm.r10[c])}\\to{f2(scm.r80[c])}$'
R = []
R.append(r'\multicolumn{5}{@{}l}{\emph{ImageNet, the 222 head-checked networks}}\\')
R.append(f"torchvision zoo & 51 & torchvision classifiers (ten of the original fourteen among them) & {pr('torchvision zoo')} & {st('torchvision zoo')}\\\\")
R.append(f"timm zoo & 72 & one timm checkpoint per architecture & {pr('timm zoo')} & {st('timm zoo')}\\\\")
R.append(f"ResNet-50 recipes & 16 & timm ResNet-50 training recipes & {pr('ResNet-50 recipes')} & {st('ResNet-50 recipes')}\\\\")
R.append(f"main zoo & 139 & the three rows above & {pr('main zoo')} & {st('main zoo')}\\\\")
R.append(f"held-out timm zoo & 55 & further timm classifiers, held out until their test & {pr('held-out timm zoo')} & {st('held-out timm zoo')}\\\\")
R.append(f"ResNet-101/152 recipes & 14 & recipe group, frozen & ${f2(com.pub_r1['ResNet-101/152 recipes'])}\\to{f2(com.pub_min_from30['ResNet-101/152 recipes'])}^{{a}}$ & {st('ResNet-101/152 recipes')}\\\\")
R.append(f"ResNet-18/34 recipes & 14 & recipe group, frozen & ${f2(com.pub_r1['ResNet-18/34 recipes'])}\\to{f2(com.pub_min_from30['ResNet-18/34 recipes'])}^{{a}}$ & {st('ResNet-18/34 recipes')}\\\\")
R.append(f"pooled 178 & 178 & torchvision, timm and held-out zoos & {pr('pooled 178')} & {st('pooled 178')}\\\\")
R.append(f"within lineages & 83 & pooled 178, lineages with $\\ge3$ members (18), lineage means removed & {pr('within lineage, pooled 178')} & {st('within lineage, pooled 178')}\\\\")
R.append(f"within lineages, all & 127 & all 222, lineages with $\\ge3$ members (18), lineage means removed & {pr('within lineage, all 222')} & {st('within lineage, all 222')}\\\\")
R.append(f"all 222 & 222 & every head-checked network & {pr('all 222')} & {st('all 222')}\\\\")
R.append(f"other 207 & 207 & the 222 without the ten original networks and five timm copies of their weights & {pr('other 207')} & {st('other 207')}\\\\")
R.append(r'\midrule')
R.append(f"original fourteen & 14 & AlexNet; VGG-11/13/16/19 with and without batch norm; ResNet-18/34/50/101/152 & {pr('original 14')}$^{{b}}$ & {st('original 14')}\\\\")
R.append(r'\midrule')
R.append(r'\multicolumn{5}{@{}l}{\emph{Boundary cohorts (Table~\ref{tab:boundarymap})}}\\')
R.append(r'ViT family & 22 & checkpoints of one ViT family; frozen; class-structure check only$^{c}$ & $\APCVITONE$ at $n=1$ & \\')
R.append(r'ImageNet at 64 px & 42 & networks trained at 64 pixels; frozen & & $\APCSIXFOURLO$ to $\APCSIXFOURHI$, every rank\\')
R.append(r'CIFAR-100 zoo & 66 & networks trained on CIFAR-100 & & positive at every rank\\')
R.append(f"CIFAR-100 weight decay & 21 & ResNet-18; seven weight decays, three seeds & & {sts('CIFAR-100 weight decay')}\\\\")
R.append(f"CIFAR-100 LS and wd & 20 & ResNet-18; four label-smoothing and weight-decay settings, five seeds & & {sts('CIFAR-100 label smoothing')}\\\\")
R.append(r'\midrule')
R.append(r'\multicolumn{5}{@{}l}{\emph{Other units of comparison}}\\')
R.append(r'CIFAR training runs & $\NRUNS$ & CIFAR-10/100, ResNet-18 and VGG-11-BN, five seeds; epochs 48 and 100; frozen & \multicolumn{2}{l}{within-run change, not a cross-network $r$}\\')
R.append(r'two-group contrasts & $3\times10$ & ResNet-18 against VGG-11-BN on CIFAR, five seeds each & \multicolumn{2}{l}{differences of two means}\\')
V77 = dict(re.findall(r'\\newcommand\{\\(LZBLAST(?:LO|HI)FIVE)\}\{([^}]*)\}', open(os.path.join(E4, 'numbers', 'm00_main.tex')).read()))
R.append(r'language models & $\LZMODELS$ & last layer, banking77, $m=5$, $n=1\to80$ (Appendix~\ref{app:depth}) & & ' + f"${f2(float(V77['LZBLASTLOFIVE']))}\\to{f2(float(V77['LZBLASTHIFIVE']))}$" + r'\\')
tex = r'''% Generated by scripts/num_emit.py from data/cohorts.csv and data/scorecard_full_matched.csv (224-px matched errors).
\begin{table}[h]\centering\scriptsize
\caption{\textbf{Every cohort once.}  $r$: correlation of $\log\dhat_n$ with log error (top-5 on ImageNet, 224-pixel
matched; test top-1 on CIFAR).  Published design: 2,000 uniform validation images, five draws, $n=1\to80$.
Stratified: $K=100$, $m=20$ (validation or test images), $n=m/2\to4m$.  Frozen: fixed before any feature was
read.  $^{a}$Most negative rank from $n=30$ on, as registered (''' +\
    f"$n={int(com.pub_min_from30_n['ResNet-101/152 recipes'])}$ and ${int(com.pub_min_from30_n['ResNet-18/34 recipes'])}$; at $n=80$: ${f2(com.pub_r80['ResNet-101/152 recipes'])}$ and ${f2(com.pub_r80['ResNet-18/34 recipes'])}$). " +\
    r'''$^{b}$Same five draws as the other rows; the separate validation draws of Table~\ref{tab:bridge} give
$\BRIDGEVALFOURTEENONE\to\BRIDGEVALFOURTEENEIGHTY$.  The four VGG-bn networks are not among the 222.
$^{c}$Not head-checked (Appendix~\ref{app:data}); not used in the main text.}
\label{tab:cohortsall}
\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}l r >{\raggedright\arraybackslash}p{0.30\linewidth} l l@{}}
\toprule
cohort & $N$ & composition & published, $n=1\to80$ & stratified, $n=\tfrac m2\to4m$\\
\midrule
''' + '\n'.join(R) + r'''
\bottomrule
\end{tabular}
\end{table}
'''
open(os.path.join(E4, 'tables', 'app_cohorts.tex'), 'w').write(tex)
print('wrote tables/app_cohorts.tex')
""",
# ---------------------------------------------------------------- results/analysis/scripts/num_lm_readouts.py
'results/analysis/scripts/num_lm_readouts.py': r'''import glob, json, os
import numpy as np, pandas as pd
from num_common import M, DATA, cor

zf = [f for f in glob.glob(M + 'traj_csv/zoo/*.csv') if 'smoke' not in f]
ZZ = pd.concat([pd.read_csv(f) for f in zf], ignore_index=True); ZZ['y'] = np.log(ZZ.probe_err.clip(1e-3))
ZG = ZZ.groupby(['dataset', 'model', 'layer', 'nlayers', 'm', 'n']).agg(dhat=('dhat', 'mean'), z_res=('z_res', 'mean'),
     dhat0=('dhat0', 'mean'), y=('y', 'first')).reset_index()
out = {}
for ds in ('clinc150', 'banking77'):
    g = ZG[(ZG.dataset == ds) & (ZG.m == 20)]
    g1 = g[g.n == 1]; l1 = g1[g1.layer == g1.nlayers]
    g60 = g[g.n == 60]; l60 = g60[g60.layer == g60.nlayers]
    d = dict(models=int(g.model.nunique()), K=sorted(ZZ[(ZZ.dataset == ds) & (ZZ.m == 20)].K.unique().tolist()),
             draws=int(ZZ[(ZZ.dataset == ds) & (ZZ.m == 20)].draw.nunique()),
             res_vs_measured_n1_all_units=cor(np.log(g1.dhat), g1.z_res), units_n1=len(g1),
             res_vs_measured_n1_last_layer=cor(np.log(l1.dhat), l1.z_res),
             cen_vs_measured_n60_last_layer=cor(np.log(l60.dhat), np.log(l60.dhat0)), units_last=len(l60),
             cen_vs_measured_n60_all_units=cor(np.log(g60.dhat), np.log(g60.dhat0)),

             res_vs_err_n1_last=cor(l1.z_res, l1.y), cen_vs_err_n60_last=cor(np.log(l60.dhat0), l60.y))
    out[ds] = d
json.dump(out, open(os.path.join(DATA, 'lm_readouts_clinc.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_ncstats.py
'results/analysis/scripts/num_ncstats.py': r'''import glob, os
import numpy as np, pandas as pd
import sys
from num_common import P, DATA, err_matched, err_first
ERRSRC = sys.argv[1] if len(sys.argv) > 1 else "matched"
M = os.path.join(P, "imagenet")
err = err_matched() if ERRSRC == "matched" else err_first()
lm = pd.read_csv(os.path.join(P, "confirmatory", "primary_confirmatory", "lineage_map.csv")).drop_duplicates("model").set_index("model").lineage
cen = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(M, "mech/cen_*.csv"))])
stat = cen[cen.n == 20].groupby("model")[["tight", "cent_cv", "norm_cv"]].mean()
d0 = cen.groupby(["model", "n"]).dhat0.mean().unstack()[[20, 40, 80]]
T = pd.DataFrame({"log_tight": np.log(stat.tight), "log_cent_cv": np.log(stat.cent_cv),
                  "log_norm_cv": np.log(stat.norm_cv), "cen_m": np.log(d0[20]), "cen_2m": np.log(d0[40]),
                  "cen_4m": np.log(d0[80])})
T["y"] = np.log(T.index.map(err)); T["lin"] = T.index.map(lm)
cnt = T.groupby("lin").size(); T = T[T.lin.isin(cnt[cnt >= 3].index)].copy()
assert len(T) == 127 and T.lin.nunique() == 18, (len(T), T.lin.nunique())
cols = ["log_tight", "log_cent_cv", "log_norm_cv", "cen_m", "cen_2m", "cen_4m"]
W = T[cols + ["y"]] - T.groupby("lin")[cols + ["y"]].transform("mean")
rng = np.random.default_rng(20260924); lins = T.lin.unique(); B = 2000
def r(a, b): return float(np.corrcoef(a, b)[0, 1])

picks = [np.concatenate([np.where(T.lin.values == l)[0] for l in rng.choice(lins, len(lins), replace=True)]) for _ in range(B)]
boot = {c: np.array([r(W[c].values[i], W.y.values[i]) for i in picks]) for c in cols}
rows = []
for c in cols:
    d = np.abs(boot["cen_4m"]) - np.abs(boot[c])
    rows.append(dict(stat=c, within_r=r(W[c], W.y), lo=float(np.percentile(boot[c], 2.5)), hi=float(np.percentile(boot[c], 97.5)),
                     raw_r=r(T[c], T.y), within_r_with_cen_4m=r(W[c], W.cen_4m),
                     absdiff_cen4m_minus_this=float(abs(r(W.cen_4m, W.y)) - abs(r(W[c], W.y))),
                     absdiff_lo=float(np.percentile(d, 2.5)), absdiff_hi=float(np.percentile(d, 97.5))))
R = pd.DataFrame(rows); R.to_csv(os.path.join(DATA, f"nc_metrics_{ERRSRC}.csv"), index=False)
print(R.round(3).to_string(index=False))
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_plateau.py
'results/analysis/scripts/num_plateau.py': r'''import glob, json, os
import numpy as np, pandas as pd
from num_common import M, DATA, err_matched, err_first, lineage_map, cor

def plateau(X):
    cols = np.array(X.columns, float); sl = np.diff(X.values, axis=1) / np.diff(np.log(cols))
    k = np.argmin(np.abs(sl), axis=1)
    est = np.array([X.values[i, k[i]:k[i] + 2].mean() for i in range(len(k))])
    kb = np.argmax(X.values, axis=1)
    return cols[k], cols[k + 1], est, cols[kb], X.values[np.arange(len(kb)), kb]

EM, EF = err_matched(), err_first()
lm = lineage_map()
res = {}

fa = pd.read_csv(M + 'fourarm.csv'); fa = fa[(fa.design == 'published') & (fa.arm == 'A')]
X = np.log(fa.groupby(['model', 'n']).id.mean().unstack())
l3 = lm[lm.zoo.isin(['TV', 'TIMM', 'NP'])]
X = X.loc[l3.index]; assert len(X) == 178
lo, hi, est, kmax, emax = plateau(X)
U = {}
for tag, y in (('branch_lineage_map_err', np.log(l3.err).values), ('matched', np.log(EM[l3.index]).values),
               ('first_row', np.log(EF[l3.index]).values)):
    U[tag] = dict(r_rank1=cor(X[1], y), r_rank80=cor(X[80], y), r_at_flattest=cor(est, y), r_at_max=cor(emax, y),
                  r_at_flattest_by_zoo={z: cor(est[(l3.zoo == z).values], y[(l3.zoo == z).values])
                                        for z in ['TV', 'TIMM', 'NP']})
res['uniform'] = dict(
    N=len(X), grid=[int(c) for c in X.columns],
    flattest_left_rank_counts={int(k): int(v) for k, v in pd.Series(lo).value_counts().sort_index().items()},
    flattest_left_rank_median=float(np.median(lo)),
    flattest_left_rank_q25_q75=[float(np.quantile(lo, .25)), float(np.quantile(lo, .75))],
    flattest_in_15_to_70=int(((lo >= 15) & (hi <= 70)).sum()),
    flattest_at_rank_1_2=int((lo == 1).sum()),
    flattest_left_ge_2_i_e_n_over_m_ge_1_with_m_2=int((lo >= 2).sum()),
    flattest_left_ge_3_i_e_above_own_class_of_3=int((lo >= 3).sum()),
    max_rank_median=float(np.median(kmax)),
    errors=U)
y = np.log(EM[l3.index]).values
pd.DataFrame({'model': X.index, 'zoo': l3.zoo.values, 'flat_lo': lo.astype(int), 'flat_hi': hi.astype(int),
              'flat_log_dhat': est, 'max_rank': kmax.astype(int), 'max_log_dhat': emax,
              'log_err5_matched': y}).to_csv(os.path.join(DATA, 'plateau_selected.csv'), index=False,
                                              float_format='%.6f')
q = X.quantile([0.25, 0.5, 0.75]).T; q.columns = ['log_dhat_q25', 'log_dhat_median', 'log_dhat_q75']
q['r_log_err'] = [cor(X[c], y) for c in X.columns]

q['share_flat_starts_here'] = [float(np.mean(lo == c)) for c in X.columns]
q['share_flat_covers'] = [float(np.mean((lo <= c) & (hi >= c))) for c in X.columns]
q.index.name = 'n'
q.to_csv(os.path.join(DATA, 'plateau_profile.csv'), float_format='%.6f')
med = X.median(axis=0).to_frame().T
mlo, mhi, *_ = plateau(med)
res['uniform']['median_profile'] = dict(dhat_at_1=float(np.exp(q.log_dhat_median.loc[1])),
                                        dhat_max=float(np.exp(q.log_dhat_median.max())),
                                        rank_of_max=int(q.log_dhat_median.idxmax()),
                                        flattest_pair_of_median_profile=[int(mlo[0]), int(mhi[0])])

D = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'purity/pur_[0-9]*.csv')]
              + [pd.read_csv(f) for f in glob.glob(M + 'mech/purK_*.csv')], ignore_index=True)
D = D.drop_duplicates(['model', 'design', 'draw', 'n'])
ARM = {'one_per_class': 1, 'two_per_class': 2, 'four_per_class': 4, 'K50_m20': 20, 'strat_K100_m20': 20}
res['fixed_size'] = {}
for des, m in ARM.items():
    g = D[D.design == des]
    Xd = np.log(g.groupby(['model', 'n']).dhat.mean().unstack()).dropna(axis=1)
    lo, hi, est, kmax, emax = plateau(Xd)
    o = dict(m=m, N_nets=len(Xd), grid=[int(c) for c in Xd.columns],
             flattest_left_ratio_median=float(np.median(lo / m)),
             share_flattest_at_or_above_m=float(np.mean(lo >= m)), max_ratio_median=float(np.median(kmax / m)))
    for tag, E in (('first_row', EF), ('matched', EM)):
        yd = np.log(Xd.index.map(E)).values
        o[f'r_at_flattest_{tag}'] = cor(est, yd); o[f'r_at_max_{tag}'] = cor(emax, yd)
    res['fixed_size'][des] = o
json.dump(res, open(os.path.join(DATA, 'plateau_check.json'), 'w'), indent=1)
u = res['uniform']
print('uniform:', {k: v for k, v in u.items() if k not in ('grid',)})
for des, o in res['fixed_size'].items():
    print(des, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k != 'grid'})
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_power14.py
'results/analysis/scripts/num_power14.py': r'''import glob, json, os
import numpy as np, pandas as pd
from num_common import M, DATA, err_matched, err_first, cor

DUP = ['resnet18.tv_in1k', 'resnet34.tv_in1k', 'resnet101.tv_in1k', 'resnet152.tv_in1k', 'resnet101.tv2_in1k',
       'resnet152.tv2_in1k', 'resnet50.tv_in1k', 'resnet50.tv2_in1k']
orig10 = ['alexnet', 'vgg11', 'vgg13', 'vgg16', 'vgg19', 'resnet18', 'resnet34', 'resnet50', 'resnet101', 'resnet152']
pur = pd.concat([pd.read_csv(fn) for fn in glob.glob(M + 'purity/pur_[0-9]*.csv')], ignore_index=True)
S = pur[pur.design == 'strat_K100_m20']
YS = np.log(S.groupby(['model', 'n']).dhat.mean().unstack('model'))
drop = set(DUP)
modern = [c for c in YS.columns if c not in drop and c not in orig10]

def rows_r(xm, ym):
    xm = xm - xm.mean(-1, keepdims=True); ym = ym - ym.mean(-1, keepdims=True)
    return (xm * ym).sum(-1) / np.sqrt((xm ** 2).sum(-1) * (ym ** 2).sum(-1))

out = {}
for tag, err in (('first_row', err_first()), ('matched', err_matched())):
    rng = np.random.default_rng(20260925)
    x10 = YS.loc[10, modern].values; x80 = YS.loc[80, modern].values; ye = np.log(err[modern]).values
    NS, B = 2000, 1000
    verd, r80s, r10s = [], [], []
    for _ in range(NS):
        pick = rng.choice(len(modern), 14, replace=False)
        bi = pick[rng.integers(0, 14, (B, 14))]
        lo10, hi10 = np.nanquantile(rows_r(x10[bi], ye[bi]), [.025, .975])
        lo80, hi80 = np.nanquantile(rows_r(x80[bi], ye[bi]), [.025, .975])
        r10 = cor(x10[pick], ye[pick]); r80 = cor(x80[pick], ye[pick]); r80s.append(r80); r10s.append(r10)
        ex10 = lo10 > 0 or hi10 < 0; ex80 = lo80 > 0 or hi80 < 0
        if ex10 and ex80:
            verd.append('flips' if np.sign(r10) != np.sign(r80) else 'keeps sign')
        else:
            verd.append('unresolved')
    v = pd.Series(verd).value_counts(); r80s = np.array(r80s); r10s = np.array(r10s)
    out[tag] = dict(pool=len(modern), groups=NS, boot=B,
                    share={k: float(v.get(k, 0)) / NS for k in ('flips', 'unresolved', 'keeps sign')},
                    median_r80=float(np.median(r80s)), max_r80=float(r80s.max()), min_r80=float(r80s.min()),
                    share_r80_ge_059=float(np.mean(r80s >= 0.59)), share_r80_gt_0=float(np.mean(r80s > 0)),
                    median_r10=float(np.median(r10s)), min_r10=float(r10s.min()))
json.dump(out, open(os.path.join(DATA, 'power14.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_scale.py
'results/analysis/scripts/num_scale.py': r'''import glob, os, re
import numpy as np, pandas as pd
from num_common import P, M, X, E4, err_matched, lineage_map

OUT = os.path.join(E4, 'data', 'scale'); os.makedirs(OUT, exist_ok=True)
NUMS = os.path.join(E4, 'numbers', 'm17_scale.tex')
B = 2000
SEED = 20260925

E = err_matched(); lm = lineage_map()
pc = pd.read_csv(os.path.join(OUT, 'param_counts.csv')).set_index('model')
assert len(pc) == 222 and set(pc.index) == set(E.index) and pc.params.gt(0).all()
LP = np.log(pc.params.astype(float))
LE = np.log(E)

fa = pd.read_csv(M + 'fourarm.csv'); fa = fa[(fa.design == 'published') & (fa.arm == 'A')]
assert fa.groupby('model').draw.nunique().eq(5).all()
Z178 = lm.index[lm.zoo.isin(['TV', 'TIMM', 'NP'])]; assert len(Z178) == 178
XPUB = np.log(fa.groupby(['model', 'n']).id.mean().unstack()).loc[Z178]
pur = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'purity/pur_[0-9]*.csv')], ignore_index=True)
pur = pur[pur.design == 'strat_K100_m20']
assert pur.model.nunique() == 222 and pur.groupby('model').draw.nunique().eq(5).all()
XSTR = np.log(pur.groupby(['model', 'n']).dhat.mean().unstack())

DESIGNS = [('published', XPUB, [1, 80]), ('stratified', XSTR, [10, 80])]
EXPECT = {('published', 1): +1, ('published', 80): -1, ('stratified', 10): +1, ('stratified', 80): -1}

def demean(v, g):
    v = np.asarray(v, float); G = g.max() + 1
    cnt = np.bincount(g, minlength=G)
    if v.ndim == 1:
        return v - (np.bincount(g, v, minlength=G) / cnt)[g]
    return np.column_stack([demean(v[:, j], g) for j in range(v.shape[1])])

def corr(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else np.nan

def resid(a, z):
    zz = (z * z).sum()
    return a - (a * z).sum() / zz * z if zz > 0 else a

def fe_stats(x, y, z, g):
    xd, yd, zd = demean(x, g), demean(y, g), demean(z, g)
    return dict(partial_fe=corr(resid(xd, zd), resid(yd, zd)), raw_fe=corr(xd, yd),
                r_params_err_fe=corr(zd, yd), r_params_dhat_fe=corr(zd, xd))

def partial_pooled(x, y, z):
    x = x - x.mean(); y = y - y.mean(); z = z - z.mean()
    return corr(resid(x, z), resid(y, z))

rows, wrows, info = [], [], {}
for des, XD, ns in DESIGNS:
    nets = XD.index
    fam = lm.lineage.reindex(nets); cnt = fam.value_counts()
    keep = nets[fam.map(cnt).values >= 3]
    fams = sorted(fam[keep].unique()); code = {f: i for i, f in enumerate(fams)}
    g = np.array([code[f] for f in fam[keep]])
    info[des] = dict(N_all=len(nets), N_fe=len(keep), n_fam=len(fams),
                     fam_sizes=fam[keep].value_counts().to_dict())
    z = LP[keep].values; y = LE[keep].values

    rng = np.random.default_rng(SEED)
    members = [np.where(g == k)[0] for k in range(len(fams))]
    picks = []
    for _ in range(B):
        ch = rng.choice(len(fams), len(fams), replace=True)
        idx = np.concatenate([members[k] for k in ch])
        lab = np.concatenate([np.full(len(members[k]), i) for i, k in enumerate(ch)])
        picks.append((idx, lab))
    for n in ns:
        x = XD.loc[keep, n].values
        st = fe_stats(x, y, z, g)
        bs = {k: [] for k in st}
        for idx, lab in picks:
            s = fe_stats(x[idx], y[idx], z[idx], lab)
            for k in st: bs[k].append(s[k])
        xa = XD.loc[nets, n].values; ya = LE[nets].values; za = LP[nets].values
        row = dict(design=des, n=n, N_fe=len(keep), n_fam=len(fams), N_all=len(nets))
        for k in st:
            v = np.array(bs[k]); v = v[np.isfinite(v)]
            row[k] = st[k]; row[k + '_lo'] = float(np.percentile(v, 2.5)); row[k + '_hi'] = float(np.percentile(v, 97.5))
            row[k + '_nboot'] = len(v)
        row['r_params_err_all'] = corr(za, ya); row['r_params_dhat_all'] = corr(za, xa)
        row['raw_r_all'] = corr(xa, ya); row['partial_all_nofe'] = partial_pooled(xa, ya, za)
        exp = EXPECT[(des, n)]
        row['expected_sign'] = exp
        row['pass'] = bool((np.sign(row['partial_fe']) == exp) and
                           ((row['partial_fe_lo'] > 0) if exp > 0 else (row['partial_fe_hi'] < 0)))
        rows.append(row)

        for f in fams:
            s = (fam[keep] == f).values
            xs, ys, zs = x[s], y[s], z[s]
            k = s.sum(); zvar = np.var(zs)
            if k <= 3 or zvar == 0:
                pr = np.nan
                why = 'k=3: +-1 by construction' if k == 3 else ('constant params' if zvar == 0 else '')
                if k == 3 and zvar > 0:
                    pr_c = corr(resid(xs - xs.mean(), zs - zs.mean()), resid(ys - ys.mean(), zs - zs.mean()))
                else:
                    pr_c = np.nan
            else:
                pr = corr(resid(xs - xs.mean(), zs - zs.mean()), resid(ys - ys.mean(), zs - zs.mean())); why = ''
                pr_c = pr
            wrows.append(dict(design=des, n=n, family=f, k=int(k), n_distinct_params=int(len(np.unique(zs))),
                              raw_r=corr(xs, ys), partial_r=pr, partial_r_computed=pr_c, note=why,
                              r_params_err=corr(zs, ys) if zvar > 0 else np.nan,
                              r_params_dhat=corr(zs, xs) if zvar > 0 else np.nan))

R = pd.DataFrame(rows); W = pd.DataFrame(wrows)
R.to_csv(os.path.join(OUT, 'scale_results.csv'), index=False, float_format='%.6f')
W.to_csv(os.path.join(OUT, 'within_family.csv'), index=False, float_format='%.6f')
VERDICT = 'PASS' if R['pass'].all() else 'FAIL'
pd.set_option('display.width', 250)
print(R[['design', 'n', 'N_fe', 'n_fam', 'partial_fe', 'partial_fe_lo', 'partial_fe_hi', 'raw_fe', 'raw_fe_lo',
         'raw_fe_hi', 'r_params_err_fe', 'r_params_dhat_fe', 'r_params_err_all', 'r_params_dhat_all', 'raw_r_all',
         'partial_all_nofe', 'pass']].round(3).to_string(index=False))
print('VERDICT', VERDICT)
print(info)

def f2(v, d=2):
    s = f'{v:+.{d}f}'
    return s.replace('-0.00', '+0.00') if re.fullmatch(r'-0\.0+', s) else s

def ci(lo, hi, d=2):
    return f'[{f2(lo, d)},{f2(hi, d)}]'

SRC = 'data/scale/scale_results.csv (scripts/num_scale.py; prereg experiments/trajectory/PREREG_SCALE_CONTROL.md)'
MAC = []
def mac(name, val, note):
    assert re.fullmatch(r'SC[A-Za-z]+', name), name
    MAC.append((name, str(val), f'{SRC}: {note}'))

TAG = {('published', 1): 'PUBONE', ('published', 80): 'PUBEIGHTY', ('stratified', 10): 'STRHALF',
       ('stratified', 80): 'STRFOURM'}
DESC = {('published', 1): 'published design (178; 83 in 18 families), n = 1',
        ('published', 80): 'published design (178; 83 in 18 families), n = 80',
        ('stratified', 10): 'stratified probe K=100 m=20 (222; 127 in 18 families), n = m/2 = 10',
        ('stratified', 80): 'stratified probe K=100 m=20 (222; 127 in 18 families), n = 4m = 80'}
for _, r in R.iterrows():
    t = TAG[(r.design, r.n)]; d = DESC[(r.design, r.n)]
    mac(f'SC{t}', f2(r.partial_fe), f'partial r(log dhat, log err | log params), family fixed effects, {d}')
    mac(f'SC{t}CI', ci(r.partial_fe_lo, r.partial_fe_hi), f'family-clustered bootstrap 95% CI (B=2000) of SC{t}')
    mac(f'SC{t}RAW', f2(r.raw_fe), f'unadjusted within-family r (family fixed effects, no parameter control), {d}')
    mac(f'SC{t}RAWCI', ci(r.raw_fe_lo, r.raw_fe_hi), f'family-clustered bootstrap 95% CI (B=2000) of SC{t}RAW')
    mac(f'SC{t}PARAMDHAT', f2(r.r_params_dhat_fe), f'within-family r(log params, log dhat), {d}')
    mac(f'SC{t}PARAMDHATALL', f2(r.r_params_dhat_all), f'r(log params, log dhat) over all networks of the design, {d}')
for des, tag in (('published', 'PUB'), ('stratified', 'STR')):
    r = R[R.design == des].iloc[0]
    mac(f'SC{tag}PARAMERR', f2(r.r_params_err_fe), f'within-family r(log params, log err), {des}')
    mac(f'SC{tag}PARAMERRALL', f2(r.r_params_err_all), f'r(log params, log err) over all {r.N_all} networks, {des}')
    mac(f'SCNNET{tag}', int(r.N_fe), f'networks in the pooled fixed-effects model, {des}')
mac('SCNNET', int(R[R.design == 'published'].N_fe.iloc[0]), 'networks in the pooled fixed-effects model, published design (= SCNNETPUB)')
mac('SCNNETALL', 222, 'networks with a parameter count (data/scale/param_counts.csv)')
assert R.n_fam.nunique() == 1
mac('SCNFAM', int(R.n_fam.iloc[0]), 'families with >= 3 members (same 18 on both designs)')
mac('SCNBOOT', B, 'family-clustered bootstrap resamples')
mac('SCVERDICT', VERDICT, 'pre-registered criterion: all four pooled fixed-effects partial r of the expected sign with 95% CI excluding 0')
with open(NUMS, 'w') as f:
    f.write('% Generated by scripts/num_scale.py (S0 scale control). Source of every value: data/scale/scale_results.csv.\n')
    f.write('% Pre-registration: experiments/trajectory/PREREG_SCALE_CONTROL.md (frozen Fri Sep 25 12:21:05 BST 2026).\n')
    for n_, v, s in MAC:
        f.write(f'\\newcommand{{\\{n_}}}{{{v}}} % {s}\n')
print(open(NUMS).read())
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_scorecard.py
'results/analysis/scripts/num_scorecard.py': r'''import glob
import numpy as np, pandas as pd
from num_common import M, X, DATA, err_matched, err_first
import sys
ERRSRC = sys.argv[1] if len(sys.argv) > 1 else 'matched'

B = 4000
rng = np.random.default_rng(20260925)
err = err_matched() if ERRSRC == 'matched' else err_first()
lm = pd.read_csv(X + 'primary_confirmatory/lineage_map.csv').set_index('model')
pur = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'purity/pur_[0-9]*.csv')], ignore_index=True)
pur = pur[pur.design == 'strat_K100_m20']
YI = np.log(pur.groupby(['model', 'n']).dhat.mean().unstack('model'))
LE = np.log(err)

x3 = pd.read_csv(X + 'original14_stratified/x3_pernet.csv'); x3 = x3[x3.design == 'strat_K100_m20']
Y14 = x3.pivot(index='n', columns='model', values='ly')
hd = pd.read_csv(X + 'original14_stratified/x3_headcheck.csv').set_index('model')
LE14 = np.log(hd.pub_err5)

fg = pd.read_csv(M + 'traj_csv/family_geom.csv'); fg = fg[fg.epoch == 100]
def cifar(src):
    g = fg[fg.src == src]
    Y = np.log(g.groupby(['run', 'n']).dhat.mean().unstack('run'))
    le = np.log(g.drop_duplicates('run').set_index('run').test_err)
    return Y, le
Ywd, LEwd = cifar('wd')
Yiv, LEiv = cifar('interv')

def r_of(x, y):
    return float(np.corrcoef(x, y)[0, 1])

def boot_net(x, y):
    n = len(x); idx = rng.integers(0, n, (B, n))
    xb, yb = x[idx], y[idx]
    xb = xb - xb.mean(1, keepdims=True); yb = yb - yb.mean(1, keepdims=True)
    den = np.sqrt((xb ** 2).sum(1) * (yb ** 2).sum(1)); ok = den > 0
    rb = (xb * yb).sum(1)[ok] / den[ok]
    return np.quantile(rb, [.025, .975])

def within(x, y, grp):
    df = pd.DataFrame(dict(x=x, y=y, g=grp))
    df['xd'] = df.x - df.groupby('g').x.transform('mean'); df['yd'] = df.y - df.groupby('g').y.transform('mean')
    return df

def boot_lineage(x, y, grp):
    df = pd.DataFrame(dict(x=x, y=y, g=grp)); gs = df.g.unique(); parts = {k: v for k, v in df.groupby('g')}
    out = []
    for _ in range(B):
        pick = rng.choice(gs, len(gs), replace=True)
        d = pd.concat([parts[k].assign(g=i) for i, k in enumerate(pick)])
        d['xd'] = d.x - d.groupby('g').x.transform('mean'); d['yd'] = d.y - d.groupby('g').y.transform('mean')
        if d.xd.std() > 0: out.append(r_of(d.xd, d.yd))
    return np.quantile(out, [.025, .975])

def row(label, group, Y, le, ns=(1, 10, 20, 80), lineage=None):
    units = [u for u in Y.columns if u in le.index and np.isfinite(le[u])]
    out = dict(cohort=label, group=group, N=len(units))
    for n in ns:
        x = Y.loc[n, units].values.astype(float); y = le[units].values.astype(float)
        if lineage is None:
            r = r_of(x, y); lo, hi = boot_net(x, y)
        else:
            gr = lineage.reindex(units).values
            d = within(x, y, gr); r = r_of(d.xd, d.yd); lo, hi = boot_lineage(x, y, gr)
        out[f'r{n}'] = r; out[f'lo{n}'] = lo; out[f'hi{n}'] = hi
    ex10 = out['lo10'] > 0 or out['hi10'] < 0
    ex80 = out['lo80'] > 0 or out['hi80'] < 0
    if ex10 and ex80:
        out['verdict'] = 'flips' if np.sign(out['r10']) != np.sign(out['r80']) else 'keeps sign'
    else:
        out['verdict'] = 'unresolved'
    return out

rows = []
for zoo, lab in (('TV', 'torchvision'), ('TIMM', 'timm'), ('NP', 'timm, held out')):
    cols = [c for c in YI.columns if lm.zoo.get(c) == zoo]
    rows.append(row(lab, 'zoo', YI[cols], LE))

cnt = lm.lineage.value_counts(); keep = [c for c in YI.columns if cnt[lm.lineage[c]] >= 3]
rows.append(row('within lineage', 'control', YI[keep], LE, lineage=lm.lineage))
for sub, lab in (('deep', 'ResNet-101/152 recipes'), ('basic', 'ResNet-18/34 recipes')):
    cols = [c for c in YI.columns if lm.famsub.get(c) == sub]
    rows.append(row(lab, 'control', YI[cols], LE))
cols = [c for c in YI.columns if lm.zoo.get(c) == 'R50']
rows.append(row('ResNet-50 recipes', 'control', YI[cols], LE))
rows.append(row('original 14', 'boundary', Y14, LE14))
rows.append(row('CIFAR-100 weight decay', 'boundary', Ywd, LEwd))
rows.append(row('CIFAR-100 label smoothing', 'boundary', Yiv, LEiv))
S = pd.DataFrame(rows)
S.to_csv(f'{DATA}/scorecard_full_{ERRSRC}.csv', index=False)
pd.set_option('display.width', 250)
print(S[['cohort', 'N', 'r1', 'r10', 'lo10', 'hi10', 'r20', 'r80', 'lo80', 'hi80', 'verdict']].round(3).to_string(index=False))
''',
# ---------------------------------------------------------------- results/analysis/scripts/oneimg_analyze.py
'results/analysis/scripts/oneimg_analyze.py': r'''import glob, json, os
import numpy as np, pandas as pd

E9 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.dirname(E9)
D = os.path.join(E9, 'data', 'oneimg')
rd = lambda pat: pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(D, 'raw', pat)))], ignore_index=True)
S1 = rd('stage1_*_rows.csv')
has2 = bool(glob.glob(os.path.join(D, 'raw', 'stage2_*_rows.csv')))
ERRM = pd.read_csv(os.path.join(P, 'errors', 'err_audited.csv')).set_index('model').err5_matched
ERRA = pd.read_csv(os.path.join(P, 'imagenet', 'err5_all.csv')).drop_duplicates('model').set_index('model').err5
FAM = pd.read_csv(os.path.join(P, 'continuation', 'continuation', 'family_map.csv')).drop_duplicates('model').set_index('model').fam_broad
X_two = os.path.join(P, 'confirmatory', 'blur_intervention')
chk, out = {}, {}

assert S1.model.nunique() == 222 and len(S1) == 1110, (S1.model.nunique(), len(S1))
hc = S1.groupby('model').agg(nn1=('nn1_uni2000', 'first'), ncm=('ncm_acc', 'max'))
x2s = pd.read_csv(os.path.join(X_two, 'sanity.csv')).set_index('model')
chk.update(head_nn1_min=hc.nn1.min(), head_nn1_median=hc.nn1.median(), head_nn1_argmin=hc.nn1.idxmin(),
           head_ncm_min=hc.ncm.min(), head_ncm_median=hc.ncm.median(),
           head_maxabs_vs_X2_nn1=float((hc.nn1 - x2s.nn1_uni2000.reindex(hc.index)).abs().max()),
           head_pass=bool(hc.nn1.min() > 0.05 and hc.nn1.median() > 0.3))
pur = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(P, 'imagenet', 'purity', 'pur_[0-9]*.csv'))], ignore_index=True)
pur = pur[(pur.design == 'one_per_class') & (pur.n == 1)][['model', 'draw', 'L']]
m1 = S1.merge(pur, on=['model', 'draw'])
chk.update(M1_cells=len(m1), M1_max_rel=float(((m1.L1 - m1.L).abs() / m1.L.abs()).max()))
chk['M1_pass'] = bool(chk['M1_cells'] == 1110 and chk['M1_max_rel'] < 1e-6)
S1['z'] = np.log(S1.dhat1)
chk['repro_row_err5all'] = float(np.corrcoef(S1.z, np.log(S1.model.map(ERRA)))[0, 1])
chk['repro_row_err5matched'] = float(np.corrcoef(S1.z, np.log(S1.model.map(ERRM)))[0, 1])
chk['repro_pass'] = bool(abs(chk['repro_row_err5all'] - 0.580) <= 0.03)
chk['Ma_r_fd_Sa'] = float(np.corrcoef(S1.fd, S1.S_a)[0, 1])
chk['Ma_median_absdiff'] = float((S1.fd - S1.S_a).abs().median())
chk['Ma_sd_Sa'] = float(S1.S_a.std())
chk['Ma_pass'] = bool(chk['Ma_r_fd_Sa'] >= 0.99)
chk['nn_same_max'] = float(S1.nn_same.max())

G = S1.groupby(['model', 'pop']).agg(z=('z', 'mean'), S_a=('S_a', 'mean'), pi1=('pi1', 'mean'), pi2=('pi2', 'mean'),
                                     disp=('disp', 'mean'), med_r=('med_r', 'mean'), fd=('fd', 'mean')).reset_index().set_index('model')
G['y'] = np.log(ERRM.reindex(G.index)); G['lin'] = FAM.reindex(G.index)
assert G.y.notna().all() and G.lin.notna().all()
chk['repro_net_err5matched'] = float(np.corrcoef(G.z, G.y)[0, 1])
cstar = dict(c_star=float(G.disp.median()), c_p25=float(G.disp.quantile(0.25)), c_p75=float(G.disp.quantile(0.75)),
             disp_min=float(G.disp.min()), disp_max=float(G.disp.max()), n_networks=len(G))
json.dump(cstar, open(os.path.join(D, 'cstar.json'), 'w'), indent=1)

if has2:
    S2 = rd('stage2_*_rows.csv')
    assert S2.model.nunique() == 222 and len(S2) == 1110
    for a in ('F', 'F25', 'F75', 'Faff'):
        tgt = {'F': cstar['c_star'], 'F25': cstar['c_p25'], 'F75': cstar['c_p75'], 'Faff': cstar['c_star']}[a]
        ok = S2[f'{a}_npos'] == 0
        chk[f'{a}_draws_valid'] = int(ok.sum())
        chk[f'{a}_maxabs_disp_minus_target'] = float((S2.loc[ok, f'{a}_disp'] - tgt).abs().max())
        chk[f'{a}_max_medrel'] = float(S2.loc[ok, f'{a}_medrel'].abs().max())
        chk[f'{a}_min_cos'] = float(S2.loc[ok, f'{a}_mincos'].min())
        S2[f'{a}_z'] = np.log(S2[f'{a}_dhat1'])
    chk['F_pass_manip'] = bool(chk['F_maxabs_disp_minus_target'] < 1e-8 and chk['F_max_medrel'] < 1e-10
                               and chk['F_min_cos'] > 1 - 1e-12 and chk['F_draws_valid'] == 1110)
    chk['F_gamma_median'] = float(S2.F_par.median()); chk['F_gamma_min'] = float(S2.F_par.min()); chk['F_gamma_max'] = float(S2.F_par.max())
    chk['Faff_draws_excluded'] = int(1110 - chk['Faff_draws_valid'])
    chk['Faff_networks_all_excluded'] = int((S2.groupby('model').Faff_npos.apply(lambda v: (v > 0).all())).sum())
    agg = {f'{a}_z': (f'{a}_z', 'mean') for a in ('F', 'F25', 'F75', 'Faff')}
    agg.update(F_S_a=('F_S_a', 'mean'), F_pi1=('F_pi1', 'mean'), F_pi2=('F_pi2', 'mean'))
    G = G.join(S2.groupby('model').agg(**agg))
G.to_csv(os.path.join(D, 'network_level.csv'))
pd.DataFrame([chk]).T.reset_index().rename(columns={'index': 'check', 0: 'value'}).to_csv(os.path.join(D, 'checks.csv'), index=False)

models = G.index.values; lid = pd.factorize(G.lin)[0]; groups = [np.where(lid == g)[0] for g in range(lid.max() + 1)]
B = 2000
rng_n = np.random.default_rng(20260925); IDX_N = [rng_n.integers(0, len(models), len(models)) for _ in range(B)]
rng_l = np.random.default_rng(20260924); IDX_L = []
for _ in range(B):
    pick = rng_l.integers(0, len(groups), len(groups)); IDX_L.append(np.concatenate([groups[g] for g in pick]))

def pr(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[ok], b[ok])[0, 1])

def corr(xn, yn):
    a, b = G[xn].values, G[yn].values
    r = pr(a, b); rs = float(pd.Series(a).rank().corr(pd.Series(b).rank()))
    bn = np.array([pr(a[i], b[i]) for i in IDX_N]); bl = np.array([pr(a[i], b[i]) for i in IDX_L])
    return dict(x=xn, y=yn, r=r, lo=np.nanpercentile(bn, 2.5), hi=np.nanpercentile(bn, 97.5),
                lin_lo=np.nanpercentile(bl, 2.5), lin_hi=np.nanpercentile(bl, 97.5), spearman=rs,
                nets=int((np.isfinite(a) & np.isfinite(b)).sum()))

PAIRS = [('z', 'y'), ('S_a', 'y'), ('S_a', 'z'), ('disp', 'y'), ('disp', 'z'), ('pi1', 'y'), ('pi2', 'y'), ('S_a', 'disp')]
if has2:
    PAIRS += [('F_z', 'y'), ('F25_z', 'y'), ('F75_z', 'y'), ('Faff_z', 'y'), ('F_S_a', 'y'), ('F_z', 'z'), ('F_z', 'disp'),
              ('F_S_a', 'F_z')]
C = pd.DataFrame([corr(a, b) for a, b in PAIRS]); C.to_csv(os.path.join(D, 'corr.csv'), index=False)
pd.set_option('display.width', 200)
print(pd.DataFrame([chk]).T.to_string()); print(json.dumps(cstar, indent=1)); print(C.round(3).to_string(index=False))
q = G[['S_a', 'pi1', 'pi2', 'disp']].describe().round(4); print(q.to_string())

src = ('data/oneimg/{} (scripts/oneimg_analyze.py from oneimg_compute.py; prereg '
       'experiments/trajectory/PREREG_ONEIMG_BRANCH.md)')
L = []
def mac(name, val, f, note, sign=True):
    s = (f'{val:+.2f}' if sign else f'{val:.2f}').replace('-0.00', '0.00').replace('+0.00', '0.00')
    L.append(f'\\newcommand{{\\{name}}}{{{s}}} % {src.format(f)}: {note}')
cr = C.set_index(['x', 'y'])
mac('OIREPRO', chk['repro_row_err5all'], 'checks.csv', 'reproduction of MCPURZERO: row-level r(log dhat_1, log err5_all), 1110 network-draws')
mac('OIREPRONET', chk['repro_net_err5matched'], 'checks.csv', 'network-level r(mean log dhat_1, log err5_matched), 222 networks')
mac('OIHEADMIN', chk['head_nn1_min'], 'checks.csv', f"head check: min 1-NN same-class rate, uniform 2000 images ({chk['head_nn1_argmin']})", sign=False)
mac('OIHEADMED', chk['head_nn1_median'], 'checks.csv', 'head check: median 1-NN same-class rate', sign=False)
mac('OIFDR', chk['Ma_r_fd_Sa'], 'checks.csv', 'r(finite-difference response at t=0.999, S_a) over 1110 network-draws (Theorem 1 check)')
mac('OIPIONE', float(G.pi1.median()), 'network_level.csv', 'median over networks of pibar_1', sign=False)
mac('OIPITWO', float(G.pi2.median()), 'network_level.csv', 'median over networks of pibar_2', sign=False)
mac('OISAMED', float(G.S_a.median()), 'network_level.csv', 'median over networks of S_a = pibar_2 - pibar_1')
mac('OIDISPMED', cstar['c_star'], 'cstar.json', 'c*: median over networks of disp = IQR/median of residual norms', sign=False)
mac('OIDISPLO', cstar['c_p25'], 'cstar.json', '25th percentile of network disp', sign=False)
mac('OIDISPHI', cstar['c_p75'], 'cstar.json', '75th percentile of network disp', sign=False)
NAMES = {('S_a', 'y'): 'OISAERR', ('S_a', 'z'): 'OISADHAT', ('disp', 'y'): 'OIDISPERR', ('disp', 'z'): 'OIDISPDHAT',
         ('F_z', 'y'): 'OIEQ', ('F25_z', 'y'): 'OIEQPTWENTYFIVE', ('F75_z', 'y'): 'OIEQPSEVENTYFIVE', ('Faff_z', 'y'): 'OIEQAFF',
         ('F_S_a', 'y'): 'OIEQSAERR', ('F_z', 'z'): 'OIEQORIG', ('F_z', 'disp'): 'OIEQDISP'}
LAB = {'y': 'log err5_matched', 'z': 'log dhat_1', 'S_a': 'S_a', 'disp': 'disp', 'F_z': 'arm-F log dhat_1',
       'F25_z': 'arm-F25 log dhat_1', 'F75_z': 'arm-F75 log dhat_1', 'Faff_z': 'arm-Faff log dhat_1', 'F_S_a': 'S_a on arm-F cloud'}
for k, nm in NAMES.items():
    if k not in cr.index: continue
    rw = cr.loc[k]; lab = f'r({LAB[k[0]]}, {LAB[k[1]]}), 222 networks'
    mac(nm, rw.r, 'corr.csv', lab)
    mac(nm + 'LO', rw.lo, 'corr.csv', lab + ', 2.5% network bootstrap (2000)')
    mac(nm + 'HI', rw.hi, 'corr.csv', lab + ', 97.5% network bootstrap (2000)')
if has2:
    rw = cr.loc[('F_z', 'y')]
    mac('OIEQLINLO', rw.lin_lo, 'corr.csv', 'arm-F r, 2.5% lineage bootstrap')
    mac('OIEQLINHI', rw.lin_hi, 'corr.csv', 'arm-F r, 97.5% lineage bootstrap')
    mac('OIBAR', 0.20, 'PREREG_ONEIMG_BRANCH.md', 'pre-registered bar: PASS iff arm-F r <= +0.20')
    verdict = 'PASS' if rw.r <= 0.20 else 'FAIL'
    L.append(f'\\newcommand{{\\OIVERDICT}}{{{verdict}}} % {src.format("corr.csv")}: arm-F r = {rw.r:+.3f} vs bar +0.20')
with open(os.path.join(E9, 'numbers', 'm21_one_image.tex'), 'w') as fh:
    fh.write('% one image per class, Theorem 1 second term (generated by scripts/oneimg_analyze.py; do not edit)\n')
    fh.write('\n'.join(L) + '\n')
print('\n'.join(L))
''',
# ---------------------------------------------------------------- results/analysis/scripts/ood_analyze.py
'results/analysis/scripts/ood_analyze.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from num_common import P, M, E4, err_matched, lineage_map
OUT = os.path.join(E4.replace('analysis', 'analysis') if 'analysis' in E4 else E4, 'data', 'ood')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'data', 'ood'); os.makedirs(OUT, exist_ok=True)
EXT = _SUPP_ROOT + '/experiments/ansuini_support/results/ext_tables/'
SETS = {'ImageNet-V2': 'results-imagenetv2-matched-frequency.csv', 'ImageNet-Sketch': 'results-sketch.csv',
        'ImageNet-R': 'results-imagenet-r.csv', 'ImageNet-A': 'results-imagenet-a.csv', 'ImageNet-ReaL': 'results-imagenet-real.csv'}
B, SEED = 2000, 20260925
E = err_matched(); lm = lineage_map()
LE = np.log(E)
fa = pd.read_csv(M + 'fourarm.csv'); fa = fa[(fa.design == 'published') & (fa.arm == 'A')]
Z178 = lm.index[lm.zoo.isin(['TV', 'TIMM', 'NP'])]
XPUB = np.log(fa.groupby(['model', 'n']).id.mean().unstack()).loc[Z178]
pur = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'purity/pur_[0-9]*.csv')], ignore_index=True)
pur = pur[pur.design == 'strat_K100_m20']
XSTR = np.log(pur.groupby(['model', 'n']).dhat.mean().unstack())
cen = pd.concat([pd.read_csv(f) for f in glob.glob(M + 'mech/cen_*.csv')], ignore_index=True)
XCEN = np.log(cen[cen.n == 80].groupby('model').dhat0.mean())

def timm_name(model):
    if '.' in model:
        return model
    if model.endswith('@v2'):
        return model[:-3] + '.tv2_in1k'
    return model + '.tv_in1k'

fam = lm['lineage'] if 'lineage' in lm.columns else lm.iloc[:, -1]

def boot_ci(f, models, rng):
    fams = fam.reindex(models).fillna(pd.Series(models, index=models)).values
    uf = np.unique(fams); idx = {u: np.where(fams == u)[0] for u in uf}
    vals = []
    for _ in range(B):
        draw = rng.choice(uf, len(uf), replace=True)
        ii = np.concatenate([idx[u] for u in draw])
        v = f(ii)
        if np.isfinite(v): vals.append(v)
    return np.percentile(vals, [2.5, 97.5])

def pr(x, y, z):
    X = np.column_stack([np.ones_like(z), z])
    rx = x - X @ np.linalg.lstsq(X, x, rcond=None)[0]; ry = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    return np.corrcoef(rx, ry)[0, 1]

rows, match = [], []
for sname, fn in SETS.items():
    t = pd.read_csv(EXT + fn).drop_duplicates('model').set_index('model')
    names = pd.Series({m: timm_name(m) for m in E.index})
    ok = names[names.isin(t.index)]
    match.append(dict(set=sname, matched=len(ok), of=len(E)))
    O5 = np.log(t.loc[ok.values, 'top5_err'].astype(float).values); O5 = pd.Series(O5, index=ok.index)
    O1 = pd.Series(np.log(t.loc[ok.values, 'top1_err'].astype(float).values), index=ok.index)
    rng = np.random.default_rng(SEED)
    for design, Xd, ns in (('published', XPUB, [1, 80]), ('stratified', XSTR, [10, 80])):
        mm = [m for m in Xd.index if m in O5.index and np.isfinite(O5[m])]
        for n in ns:
            x = Xd.loc[mm, n].values; y = O5[mm].values
            r = np.corrcoef(x, y)[0, 1]; lo, hi = boot_ci(lambda ii: np.corrcoef(x[ii], y[ii])[0, 1], np.array(mm), rng)
            r1 = np.corrcoef(x, O1[mm].values)[0, 1]
            rows.append(dict(set=sname, stat=f'r(log dhat_{n}, log OOD err5)', design=design, N=len(mm), r=r, lo=lo, hi=hi, r_top1=r1))
    mm = [m for m in XCEN.index if m in O5.index and np.isfinite(O5[m]) and m in LE.index]
    x = XCEN[mm].values; y = O5[mm].values; z = LE[mm].values
    r = pr(x, y, z); lo, hi = boot_ci(lambda ii: pr(x[ii], y[ii], z[ii]), np.array(mm), rng)
    r1 = pr(x, O1[mm].values, z)
    rid = np.corrcoef(y, z)[0, 1]
    rows.append(dict(set=sname, stat='partial r(log class-means-only 4m, log OOD err5 | log ID err5)', design='stratified', N=len(mm), r=r, lo=lo, hi=hi, r_top1=r1, r_ood_id=rid))
R = pd.DataFrame(rows); R.to_csv(os.path.join(OUT, 'ood_results.csv'), index=False)
pd.DataFrame(match).to_csv(os.path.join(OUT, 'ood_match.csv'), index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 70)
print(pd.DataFrame(match).to_string(index=False)); print(R.round(3).to_string(index=False))
part = R[R.stat.str.startswith('partial')]
hits = part[(part.r.abs() >= 0.3) & ((part.lo > 0) | (part.hi < 0))]
signs = np.sign(hits.r).value_counts()
verdict = 'PASS' if (len(signs) and signs.max() >= 2) else 'FAIL'
print('partial hits:', hits[['set', 'r', 'lo', 'hi']].round(3).to_dict('records')); print('verdict:', verdict)
''',
# ---------------------------------------------------------------- results/analysis/scripts/shifted_sets_emit.py
'results/analysis/scripts/shifted_sets_emit.py': r'''import os, numpy as np, pandas as pd
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = ['% Generated by scripts/shifted_sets_emit.py from data/ood/ood_results.csv (scripts/ood_analyze.py, prereg experiments/trajectory/PREREG_OOD_ERROR.md),',
     '% data/era/era_results.csv (scripts/era_analyze.py, post hoc) and data/lmcount/lm_within.csv (scripts/lmcount_analyze.py).']
def f2(v): return f'{v:+.2f}'
O = pd.read_csv(os.path.join(H, 'data/ood/ood_results.csv'))
key = {'ImageNet-V2': 'V', 'ImageNet-Sketch': 'S', 'ImageNet-R': 'R', 'ImageNet-A': 'A', 'ImageNet-ReaL': 'L'}
tag = {('published', 'r(log dhat_1, log OOD err5)'): 'PONE', ('published', 'r(log dhat_80, log OOD err5)'): 'PEIGHTY',
       ('stratified', 'r(log dhat_10, log OOD err5)'): 'SHALF', ('stratified', 'r(log dhat_80, log OOD err5)'): 'SFOURM'}
for _, r in O.iterrows():
    k = key[r.set]
    if r.stat.startswith('partial'):
        nm = f'OOD{k}PART'
    else:
        nm = f'OOD{k}' + tag[(r.design, r.stat)]
    L.append(f'\\newcommand{{\\{nm}}}{{{f2(r.r)}}} % {r.set}, {r.stat}, {r.design}, N={int(r.N)}')
    L.append(f'\\newcommand{{\\{nm}CI}}{{[{f2(r.lo)},{f2(r.hi)}]}} % family-clustered bootstrap 95%')
    L.append(f'\\newcommand{{\\{nm}N}}{{{int(r.N)}}}')
sw = O[~O.stat.str.startswith('partial')]
pos = sw[sw.stat.str.contains('dhat_1,|dhat_10,')]; neg = sw[sw.stat.str.contains('dhat_80')]
L.append(f'\\newcommand{{\\OODPOSLO}}{{{f2(pos.r.min())}}} % smallest positive-branch r over the five OOD sets and two designs')
L.append(f'\\newcommand{{\\OODPOSHI}}{{{f2(pos.r.max())}}}')
L.append(f'\\newcommand{{\\OODNEGLO}}{{{f2(neg.r.min())}}}')
L.append(f'\\newcommand{{\\OODNEGHI}}{{{f2(neg.r.max())}}}')
L.append(f'\\newcommand{{\\OODALLEXCL}}{{{int(((sw.lo > 0) | (sw.hi < 0)).sum())}}} % of {len(sw)} switch correlations with intervals excluding zero')
L.append(f'\\newcommand{{\\OODALLN}}{{{len(sw)}}}')
E = pd.read_csv(os.path.join(H, 'data/era/era_results.csv'))
for _, r in E.iterrows():
    g = 'ERAVTWO' if 'V2' in r.group else 'ERAVONE'; n = 'HALF' if r.n == 10 else 'FOURM'
    L.append(f'\\newcommand{{\\{g}{n}}}{{{f2(r.r)}}} % {r.group}, n={int(r.n)}, N={int(r.N)} (post hoc)')
    L.append(f'\\newcommand{{\\{g}{n}CI}}{{[{f2(r.lo)},{f2(r.hi)}]}} % network bootstrap 95%')
    L.append(f'\\newcommand{{\\{g}N}}{{{int(r.N)}}}') if n == 'HALF' else None
T = pd.read_csv(os.path.join(H, 'data/lmcount/lm_within.csv'))
c = T[(T.dataset == 'clinc150') & (T.m == 5)]; b = T[(T.dataset == 'banking77') & (T.m == 5)]
L.append(f'\\newcommand{{\\LMCNT}}{{{len(c)}}} % clinc models (m=5)')
L.append(f'\\newcommand{{\\LMCINVLO}}{{{int((c.r1 < 0).sum())}}} % clinc m=5: within-model Spearman at n=1 negative')
L.append(f'\\newcommand{{\\LMCINVHI}}{{{int((c.r80 > 0).sum())}}} % clinc m=5: positive at n=80=16m')
L.append(f'\\newcommand{{\\LMCINVBOTH}}{{{int(((c.r1 < 0) & (c.r80 > 0)).sum())}}} % clinc m=5: both')
L.append(f'\\newcommand{{\\LMCINVBOTHFOURM}}{{{int(((c.r1 < 0) & (c.r4m > 0)).sum())}}} % clinc m=5: both, with the upper count at 4m=20')
L.append(f'\\newcommand{{\\LMBINVLO}}{{{int((b.r1 < 0).sum())}}} % banking77 m=5: negative at n=1')
L.append(f'\\newcommand{{\\LMBINVBOTH}}{{{int(((b.r1 < 0) & (b.r80 > 0)).sum())}}} % banking77 m=5: both at n=1 and 16m')
open(os.path.join(H, 'numbers/m20_shifted_sets.tex'), 'w').write('\n'.join(x for x in L if x) + '\n')
print('\n'.join(x.split(' %')[0] for x in L[2:] if x))
''',
# ---------------------------------------------------------------- results/analysis/scripts/wrrev_analyze.py
'results/analysis/scripts/wrrev_analyze.py': r'''import numpy as np, pandas as pd
from scipy.stats import spearmanr
from pathlib import Path
H = Path(__file__).resolve().parent.parent
c = pd.read_csv(H / "data/ncruns/cohort_checkpoints_m20.csv")
rows = []
for run, g in c.groupby("model".split("@")[0] if False else "run"):
    pass

c["runid"] = c["parent"] + "/" + c["run"]
for rid, g in c.groupby("runid"):
    g = g.sort_values("epoch")
    le = np.log(g.test_err.values)
    r10 = spearmanr(g.logd_10, le).correlation; r80 = spearmanr(g.logd_80, le).correlation
    rows.append(dict(runid=rid, parent=g.parent.iloc[0], n_ckpt=len(g), rho_half=r10, rho_4m=r80,
                     err_first=g.test_err.iloc[0], err_last=g.test_err.iloc[-1], pair=(r10 > 0) and (r80 < 0)))
R = pd.DataFrame(rows); R.to_csv(H / "data/wrrev/cohort_within_run_error.csv", index=False)
t = pd.read_csv(H / "data/ncruns/runs20_checkpoints.csv"); t = t[t.m == 20]
rows2 = []
for run, g in t.groupby("run"):
    a = g[g.epoch == 48]; b = g[g.epoch == 100]
    if len(a) != 1 or len(b) != 1:
        rows2.append(dict(run=run, ok=False)); continue
    a, b = a.iloc[0], b.iloc[0]
    rows2.append(dict(run=run, ok=True, err48=a.test_err, err100=b.test_err, d10=b.logd_10 - a.logd_10, d80=b.logd_80 - a.logd_80,
                      err_fell=b.test_err < a.test_err, pair=(b.test_err < a.test_err) and (b.logd_10 < a.logd_10) and (b.logd_80 > a.logd_80)))
T = pd.DataFrame(rows2); T.to_csv(H / "data/wrrev/runs20_pairs.csv", index=False)
n51, k51 = len(R), int(R.pair.sum()); n20, k20 = int(T.ok.sum()), int(T[T.ok].pair.sum())
verdict = "PASS" if (k51 >= int(np.ceil(0.75 * n51)) and k20 == 20 and n20 == 20) else "FAIL"
print(f"cohort: {k51} of {n51} runs with (+,-); median rho m/2 {R.rho_half.median():+.3f}, 4m {R.rho_4m.median():+.3f}")
print("by parent:", R.groupby("parent").pair.agg(['sum','count']).to_dict())
print(f"20 runs: {k20} of {n20} with (+,-); error fell in {int(T[T.ok].err_fell.sum())}")
print("verdict:", verdict)
with open(H / "numbers/m22_within_run.tex", "w") as f:
    src = "% data/wrrev/*.csv (scripts/wrrev_analyze.py; prereg experiments/trajectory/PREREG_WITHINRUN_REVERSAL.md)"
    f.write(f"\\newcommand{{\\WRPAIRS}}{{{k51}}} {src}: cohort runs with (+,-)\n")
    f.write(f"\\newcommand{{\\WRRUNS}}{{{n51}}} {src}\n")
    f.write(f"\\newcommand{{\\WRMEDHALF}}{{{R.rho_half.median():+.2f}}} {src}: median within-run Spearman, log dhat_10 vs log err\n")
    f.write(f"\\newcommand{{\\WRMEDFOURM}}{{{R.rho_4m.median():+.2f}}} {src}: median within-run Spearman, log dhat_80 vs log err\n")
    f.write(f"\\newcommand{{\\WRTWENTYPAIRS}}{{{k20}}} {src}: pre-registered runs with (+,-)\n")
    f.write(f"\\newcommand{{\\WRVERDICT}}{{{verdict}}} {src}\n")
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_round.py
'results/analysis/scripts/num_round.py': r'''import glob
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
defs = {}
for f in sorted(glob.glob(str(HERE / "numbers" / "*.tex"))):
    if f.endswith("m14_rounded.tex"):
        continue
    for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", open(f).read()):
        defs[m.group(1)] = (m.group(2), Path(f).name)

NUM = re.compile(r"^([+-]?)(\d+)\.(\d+)$")

def rnd(v):
    m = NUM.match(v.strip())
    if not m:
        return None
    sign, ip, fp = m.groups()
    x = float(ip + "." + fp)
    if x >= 10:
        return None
    if x >= 0.1:
        s = f"{x:.2f}"
    elif x == 0:
        s = "0"
    else:
        s = f"{x:.2g}"
        if "e" in s:
            return None
    return sign + s

lines = ["% Generated by scripts/num_round.py: rounded copies (prefix r) of plain numeric macros, for the main text."]
n = 0
for k, (v, src) in sorted(defs.items()):
    r = rnd(v)
    if r is None or ("r" + k) in defs:
        continue
    lines.append(f"\\newcommand{{\\r{k}}}{{{r}}} % {k}={v} ({src})")
    n += 1
(HERE / "numbers" / "m14_rounded.tex").write_text("\n".join(lines) + "\n")
print(n, "rounded macros")
''',
# ---------------------------------------------------------------- results/analysis/scripts/reflinv_analyze.py
'results/analysis/scripts/reflinv_analyze.py': r'''import glob, json, math, os, re
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); E7 = os.path.dirname(HERE); P = os.path.dirname(E7)
RAW = os.path.join(E7, 'data', 'reflinv', 'raw'); OUTD = os.path.join(E7, 'data', 'reflinv')

STATS = [

    ('knn1_strat', '1-NN accuracy (leave-one-out)', 'lin', 'KNNONE', True),
    ('knn5_strat', '5-NN accuracy (leave-one-out)', 'lin', 'KNNFIVE', True),
    ('intr_frac_m2', 'foreign fraction, $m/2$ neighbours', 'lin', 'FOREIGN', True),
    ('hub10', 'hubness (skewness, $k=10$)', 'lin', 'HUB', False),
    ('ncm', 'nearest-class-mean accuracy$^\\dagger$', 'lin', 'NCM', False),
    ('KornR2', 'class separation $R^2$ (cosine)', 'lin', 'KORN', True),
    ('dhat_n1', '$\\log\\dhat_1$', 'log', 'DONE', False),
    ('dhat_n10', '$\\log\\dhat_{10}$ ($n=m/2$)', 'log', 'DTEN', True),
    ('dhat_n20', '$\\log\\dhat_{20}$ ($n=m$)', 'log', 'DTWENTY', False),
    ('dhat_n40', '$\\log\\dhat_{40}$ ($n=2m$)', 'log', 'DFORTY', False),
    ('dhat_n80', '$\\log\\dhat_{80}$ ($n=4m$)', 'log', 'DEIGHTY', True),

    ('NC1', 'NC1 $=\\mathrm{tr}(\\Sigma_W\\Sigma_B^+)/K$', 'log', 'NCONE', True),
    ('NC2sd1', 'NC2 (s.d.\\ of class-mean cosines)', 'lin', 'NCTWO', True),
    ('CDNV', 'CDNV', 'log', 'CDNV', True),
    ('KornR2euc', 'class separation $R^2$ (squared Euclidean)', 'lin', 'KORNEUC', False),
    ('tau', 'within-class spread ratio $\\tau$', 'log', 'TAU', True),
    ('trSW', 'within-class spread $\\mathrm{tr}\\,\\Sigma_W$', 'log', 'TRSW', False),
    ('cent_cv', 'class-mean-distance CV', 'lin', 'CV', True),
    ('PR_strat', 'participation ratio', 'log', 'PR', True),
    ('alpha_strat', 'spectral decay $\\alpha$', 'lin', 'ALPHA', True),
    ('RankMe_strat', 'RankMe (centred)', 'log', 'RANKME', True),
    ('RankMe_unc', 'RankMe (uncentred)', 'log', 'RANKMEUNC', False),
    ('G_n40', 'gap statistic $G_{2m}$', 'lin', 'GFORTY', False),
    ('G_n80', 'gap statistic $G_{4m}$', 'lin', 'GEIGHTY', True),
    ('dhat0_n80', 'class-means-only $\\log\\dcen_{4m}$', 'log', 'DCEN', True),
    ('dhatres_n9', 'residuals-only $\\log\\dres_9$', 'log', 'DRES', True),
]
SETS = (('dev', 'DEV', 'development'), ('heldout', 'HO', 'held-out'))
FP_REL = 1e-9

def load():
    fs = sorted(glob.glob(os.path.join(RAW, 'reflinv_[a-e].csv')))
    D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    return D, fs

def checks(D):
    c = {}
    O = D[D.cloud == 'orig'].set_index('model'); Rf = D[D.cloud == 'refl'].set_index('model')
    c['networks'] = {s: int((O.set == s).sum()) for s, _, _ in SETS}
    c['knn1_orig_min'] = float(O.knn1_strat.min()); c['knn1_orig_median'] = float(O.knn1_strat.median()); c['chance'] = 0.01
    c['mu_relerr_max'] = float(O.mu_relerr.max())
    c['sB_ratio_max'] = float(O.sB_ratio.max())

    H = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(P, 'readouts', 'hrace', 'hrace_[a-e].csv')))])
    H = H[H.draw == 0].drop_duplicates('model').set_index('model')
    cols = ['dhat_n1', 'dhat_n10', 'dhat_n20', 'dhat_n40', 'dhat_n80', 'knn1_strat', 'knn5_strat', 'intr_frac_m2', 'NC1', 'trWB',
            'NC2ang', 'CDNV', 'KornR2', 'cent_cv', 'G_n40', 'G_n80', 'dhat0_n80', 'tau', 'dhatres_n9', 'PR_strat', 'RankMe_strat', 'alpha_strat']
    common = O.index.intersection(H.index); c['hrace_matched'] = int(len(common))
    rel = {}
    for k in cols:
        a = O.loc[common, k].astype(float); b = H.loc[common, k].astype(float)
        rel[k] = float((np.abs(a - b) / np.maximum(np.abs(b), 1e-300)).max())
    c['hrace_max_relerr'] = rel

    G = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(P, 'readouts', 'followup', 'refl_*_[ab].csv')))])
    G = G[G.m == 20]
    e_L, e_d = [], []
    for n in (1, 2, 3, 5, 10, 20, 40, 80):
        g = G[G.n == n].set_index('model').reindex(O.index)
        e_L.append(float(np.abs(O[f'logL_n{n}'] - g.logL).max()))
        e_d.append(float(np.abs((Rf[f'logL_n{n}'] - O[f'logL_n{n}']) - g.dlogL_reflect).max()))
    c['appG_logL_maxabs'] = max(e_L); c['appG_dlogL_maxabs'] = max(e_d)
    return c

def tr(x, scale):
    return np.log(x) if scale == 'log' else x

def summarise(D):
    O = D[D.cloud == 'orig'].set_index('model'); Rf = D[D.cloud == 'refl'].set_index('model').loc[O.index]
    rows, per = [], []
    for key, label, scale, tag, hr in STATS:
        a = tr(O[key].astype(float), scale); b = tr(Rf[key].astype(float), scale); d = (b - a).abs()
        per.append(pd.DataFrame({'model': O.index, 'set': O.set.values, 'stat': key, 'orig': O[key].values, 'refl': Rf[key].values,
                                 'abs_delta': d.values, 'signed_delta': (b - a).values}))
        for s, st, _ in SETS:
            m = (O.set == s).values; dd = d[m]; sd = float(a[m].std(ddof=1))
            rows.append(dict(stat=key, label=label, scale=scale, tag=tag, horse_race=hr, set=s, n=int(m.sum()),
                             med=float(dd.median()), q1=float(dd.quantile(.25)), q3=float(dd.quantile(.75)), mx=float(dd.max()),
                             sd=sd, med_rel=float(dd.median() / sd), mx_rel=float(dd.max() / sd),
                             med_signed=float((b - a)[m].median()), share_up=float(((b - a)[m] > 0).mean())))
    S = pd.DataFrame(rows)
    inv = S.groupby('stat').mx_rel.max() < FP_REL
    S['fixed'] = S.stat.map(inv)
    return S, pd.concat(per, ignore_index=True)

def sig2(x):
    if x == 0 or not np.isfinite(x):
        return '0' if x == 0 else '---'
    e = math.floor(math.log10(abs(x)))
    if abs(x) < 1e-3:
        mnt = round(x / 10 ** e, 1)
        if abs(mnt) >= 10: mnt /= 10; e += 1
        return f'{mnt:.1f}\\times10^{{{e}}}'
    dec = max(1 - e, 0); v = round(x, 1 - e)
    return f'{v:.{dec}f}'

def sig2s(x):
    v = sig2(x)
    return v if v.startswith('-') or v == '0' else '+' + v

def main():
    D, fs = load()
    C = checks(D); S, PER = summarise(D)
    S.to_csv(os.path.join(OUTD, 'summary.csv'), index=False); PER.to_csv(os.path.join(OUTD, 'per_network.csv'), index=False)
    fixed = sorted(S[S.fixed].stat.unique(), key=[k for k, *_ in STATS].index); moved = [k for k, *_ in STATS if k not in fixed]
    C['fixed'] = fixed; C['moved'] = moved; C['fp_rule'] = f'largest |Delta| < {FP_REL:g} x across-network SD in every network of both sets'
    C['fixed_max_rel'] = float(S[S.fixed].mx_rel.max()); C['fixed_max_abs'] = float(S[S.fixed].mx.max())
    C['inputs'] = [os.path.relpath(f, E7) for f in fs]
    json.dump(C, open(os.path.join(OUTD, 'checks.json'), 'w'), indent=1)

    src = 'data/reflinv/summary.csv (scripts/reflinv_analyze.py; reflection through the class means, K=100, m=20 probe)'
    L = ['% Generated by scripts/reflinv_analyze.py .  Two significant figures; each macro commented with its source.',
         '% |Delta| = |s(X^-) - s(X)|, on the log scale for estimates and positive scale/ratio statistics (scale column of summary.csv).']
    taken = set()
    for f in glob.glob(os.path.join(E7, 'numbers', '*.tex')):
        if not f.endswith('m18_reflection.tex'):
            taken |= set(re.findall(r'\\(?:re)?newcommand\{\\([A-Za-z]+)\}', open(f).read()))
    mine = set()
    def mac(k, v, note):
        assert k.isalpha() and k.startswith('RI') and k not in taken and k not in mine, k
        mine.add(k); L.append(f'\\newcommand{{\\{k}}}{{{v}}} % {note}')
    mac('RIDEVN', str(C['networks']['dev']), 'data/reflinv/checks.json: development networks (Appendix G, readouts/followup/refl_dev_*.csv)')
    mac('RIHON', str(C['networks']['heldout']), 'data/reflinv/checks.json: held-out networks (Appendix G, readouts/followup/refl_np_*.csv)')
    mac('RINNETS', str(C['networks']['dev'] + C['networks']['heldout']), 'data/reflinv/checks.json: all networks')
    mac('RINFIXED', str(len(fixed)), 'data/reflinv/checks.json: statistics left fixed to floating-point level')
    mac('RINMOVED', str(len(moved)), 'data/reflinv/checks.json: statistics moved')
    mac('RIFIXEDMAXREL', sig2(C['fixed_max_rel']), 'data/reflinv/checks.json: largest |Delta|/SD over all fixed statistics and all 79 networks')
    mac('RIKNNMIN', sig2(C['knn1_orig_min']), 'data/reflinv/checks.json: smallest probe 1-NN accuracy, original clouds (chance 0.01)')
    for _, r in S.iterrows():
        st = dict(dev='DEV', heldout='HO')[r.set]; base = 'RI' + r.tag + st
        note = f'{src}: {r.stat}, {r.set} ({r.n}), scale {r.scale}'
        mac(base + 'MED', sig2(r.med), note + ': median |Delta|')
        mac(base + 'LO', sig2(r.q1), note + ': lower quartile of |Delta|')
        mac(base + 'HI', sig2(r.q3), note + ': upper quartile of |Delta|')
        mac(base + 'REL', sig2(r.med_rel), note + ': median |Delta| / SD over original clouds')
        mac(base + 'MAX', sig2(r.mx), note + ': largest |Delta|')
        mac(base + 'MAXREL', sig2(r.mx_rel), note + ': largest |Delta| / SD')
        mac(base + 'SD', sig2(r.sd), note + ': SD over original clouds')
        if r.stat in moved:
            mac(base + 'SGN', sig2s(r.med_signed), note + ': median signed change s(X^-) - s(X)')
            mac(base + 'UP', str(int(round(r.share_up * r.n))), note + f': networks (of {r.n}) where the statistic goes up')
    open(os.path.join(E7, 'numbers', 'm18_reflection.tex'), 'w').write('\n'.join(L) + '\n')

    lab = {k: l for k, l, *_ in STATS}; scl = {k: s for k, _, s, *_ in STATS}; tag = {k: t for k, _, _, t, _ in STATS}
    T = [r'% Generated by scripts/reflinv_analyze.py ; numbers from numbers/m18_reflection.tex (RI macros).',
         r'\begin{table}[htb]\centering\scriptsize\setlength{\tabcolsep}{3pt}',
         r'\caption{\textbf{What the reflection through the class means leaves fixed.}  Every point of the stratified probe'
         r' ($K=100$, $m=20$) is replaced by its mirror image through its class mean, $x\mapsto2\mu_y-x$, on the'
         r' $\RIDEVN$ development and $\RIHON$ held-out networks of Table~\ref{tab:G_reflect}, and each statistic is computed'
         r' on both clouds.  $|\Delta|$ is the size of the change, on the log scale where marked: its median over'
         r" networks with the interquartile range, and the median divided by the statistic's standard deviation"
         r" across the original networks (``/spread'').  Top: statistics the reflection moves.  Bottom: statistics it"
         r' leaves fixed, with the largest change in any network; all are at rounding level, at most $\RIFIXEDMAXREL$'
         r' of the spread.  Statistics are the horse-race ones (Table~\ref{tab:horserace}) computed on the probe;'
         r' the horse-race rows on other image sets (1-NN at ten per class, the uniform design) are not included.'
         r'  $^\dagger$Not in the horse race.}',
         r'\label{tab:G_reflinv}',
         r'\begin{tabular}{@{}lcrrrr@{}}\toprule',
         r' & & \multicolumn{2}{c}{development ($\RIDEVN$)} & \multicolumn{2}{c}{held-out ($\RIHON$)}\\'
         r'\cmidrule(lr){3-4}\cmidrule(l){5-6}',
         r'statistic & scale & median $|\Delta|$ [IQR] & /spread & median $|\Delta|$ [IQR] & /spread\\\midrule',
         r'\multicolumn{6}{@{}l}{\emph{moved by the reflection}}\\']
    for k in moved:
        t = tag[k]
        T.append(f'{lab[k]} & {scl[k]} & $\\RI{t}DEVMED$ $[\\RI{t}DEVLO,\\RI{t}DEVHI]$ & $\\RI{t}DEVREL$'
                 f' & $\\RI{t}HOMED$ $[\\RI{t}HOLO,\\RI{t}HOHI]$ & $\\RI{t}HOREL$\\\\')
    T.append(r'\midrule\multicolumn{6}{@{}l}{\emph{left fixed: largest $|\Delta|$ over networks, and the same as a share of the spread}}\\')
    for k in fixed:
        t = tag[k]
        T.append(f'{lab[k]} & {scl[k]} & $\\RI{t}DEVMAX$ & $\\RI{t}DEVMAXREL$ & $\\RI{t}HOMAX$ & $\\RI{t}HOMAXREL$\\\\')
    T += [r'\bottomrule\end{tabular}\end{table}']
    open(os.path.join(E7, 'tables', 'app_reflinv.tex'), 'w').write('\n'.join(T) + '\n')

    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
    print(json.dumps({k: v for k, v in C.items() if k != 'inputs'}, indent=1))
    show = S.pivot_table(index='stat', columns='set', values=['med', 'med_rel', 'mx_rel', 'med_signed', 'share_up'], sort=False)
    print(show.to_string(float_format=lambda v: f'{v:.3g}'))

if __name__ == '__main__':
    main()
''',
# ---------------------------------------------------------------- results/analysis/scripts/dups_common.py
'results/analysis/scripts/dups_common.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import glob, json, os
import numpy as np, pandas as pd

P = _SUPP_ROOT + '/results/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data', 'dups'); RAW = os.path.join(OUT, 'raw')
B, SEED = 2000, 20260925

def err_matched():
    a = pd.read_csv(P + 'errors/err_audited.csv').set_index('model')
    assert len(a) == 222
    return a.err5_matched

def lineage():
    lm = pd.read_csv(P + 'confirmatory/primary_confirmatory/lineage_map.csv').set_index('model')
    assert len(lm) == 222
    return lm.lineage

def read_shards(tag):
    fs = sorted(glob.glob(os.path.join(RAW, f'{tag}_[0-9]*.csv')), key=lambda f: int(f.rsplit('_', 1)[1].split('.')[0]))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True), len(fs)

def t1_arrays():
    fs = sorted(glob.glob(os.path.join(RAW, 't1_[0-9]*.npz')), key=lambda f: int(f.rsplit('_', 1)[1].split('.')[0]))
    names, S, R, A = [], [], [], []
    for f in fs:
        z = np.load(f)
        names += list(z['models']); S.append(z['s_a']); R.append(z['rho'])
        A.append(np.unpackbits(z['A_packed'], axis=2)[:, :, :1000].astype(bool))
    return names, np.concatenate(S), np.concatenate(R), np.concatenate(A)

def wordnet():
    return json.load(open(os.path.join(RAW, 'wordnet_leaves.json')))

class FamBoot:

    def __init__(self, models, fam=None, b=B, seed=SEED):
        fam = lineage() if fam is None else fam
        f = fam.reindex(models).fillna(pd.Series(models, index=models)).values
        uf = np.unique(f); members = {u: np.where(f == u)[0] for u in uf}
        rng = np.random.default_rng(seed)
        self.picks = [np.concatenate([members[u] for u in rng.choice(uf, len(uf), replace=True)]) for _ in range(b)]
        self.nfam = len(uf)

    def ci(self, fn):
        v = np.array([fn(ii) for ii in self.picks], float); v = v[np.isfinite(v)]
        return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))

def pearson(a, b):
    return float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])
''',
# ---------------------------------------------------------------- results/analysis/scripts/num_common.py
'results/analysis/scripts/num_common.py': r'''import os as _supp_os; _SUPP_ROOT = _supp_os.path.abspath(_supp_os.path.join(_supp_os.path.dirname(_supp_os.path.abspath(__file__)), '../../..'))
import os
import numpy as np, pandas as pd

P = _SUPP_ROOT + '/results/'
M = P + 'imagenet/'
X = P + 'confirmatory/'
HERE = os.path.dirname(os.path.abspath(__file__))
E4 = os.path.dirname(HERE)
DATA = os.path.join(E4, 'data')
os.makedirs(DATA, exist_ok=True)

def err_matched():
    a = pd.read_csv(P + 'errors/err_audited.csv').set_index('model')
    assert len(a) == 222
    return a.err5_matched

def err_first():
    return pd.read_csv(M + 'err5_all.csv').drop_duplicates('model').set_index('model').err5

def lineage_map():
    lm = pd.read_csv(X + 'primary_confirmatory/lineage_map.csv').set_index('model')
    assert len(lm) == 222
    return lm

def cor(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1])
''',
# ---------------------------------------------------------------- results/readouts/hr_macros.py
'results/readouts/hr_macros.py': r'''fs=sorted(glob.glob('hrace/hrace_[a-e].csv')); H=pd.concat([pd.read_csv(f) for f in fs])
numc=[c for c in H.columns if c not in ('model','pop','draw')]; Hg=H.groupby(['model','pop'],as_index=False)[numc].mean(); Hg=Hg[Hg.err5.notna()&(Hg.err5>0)]; Hg['y']=np.log(Hg.err5)
def tfh(c,x):
    if c.startswith(('knn','P1_','KornR2')): return np.log(np.clip(1-x,1e-4,None))
    return np.log(np.clip(x,1e-12,None))
def rci_(x,y,B=2000,seed=0):
    ok=np.isfinite(x)&np.isfinite(y); x,y=x[ok],y[ok]; r=pearsonr(x,y)[0]; rs=np.random.default_rng(seed); n=len(x)
    bs=[pearsonr(x[i],y[i])[0] for i in (rs.integers(0,n,n) for _ in range(B))]; return r,np.percentile(bs,2.5),np.percentile(bs,97.5)
P3=Hg[Hg['pop']!='VIT']; VT=Hg[Hg['pop']=='VIT']; MAIN=Hg[Hg['pop']=='main']; HO=Hg[Hg['pop'].isin(['NP','FAM'])]
mac('HRN',len(P3),'{:d}','horse race pooled 3 collections'); mac('HRNVIT',len(VT),'{:d}'); mac('HRNMAIN',len(MAIN),'{:d}'); mac('HRNHO',len(HO),'{:d}')
race=[('knn1_strat','1-NN accuracy, probe ($K{=}100$, $m{=}20$)','KNNONE'),('knn1_ten','1-NN accuracy, 10 per class $\\times$ 1000','KNNTEN'),('knn5_strat','5-NN accuracy, probe','KNNFIVE'),('knn1_pub','1-NN accuracy, published design','KNNPUB'),
      ('NC1','NC1 (Papyan et al.)','NCONE'),('intr_frac_m2','foreign fraction among $m/2$ neighbours','INTR'),('dhat_n10','$\\dhat_{10}$ (below $m$)','DTEN'),('dhatpub_n1','$\\dhat_1$, published design','DPUB'),
      ('dhatres_n9','residual-only $\\dres_9$','DRES'),('dhat0_n80','centroid-only $\\dcen_{4m}$','DCEN'),('G_n80','gap statistic $G_{4m}$','GAP'),('dhat_n80','$\\dhat_{4m}$','DEIGHTY'),('tau','within-class spread ratio $\\tau$','TAU'),
      ('KornR2','class separation $R^2$ (Kornblith et al.)','KORN'),('NC2ang','NC2 equiangularity','NCTWO'),('CDNV','CDNV (Galanti et al.)','CDNV'),('cent_cv','centroid-distance CV','CV'),('alpha_pub','spectral decay $\\alpha$','ALPHA'),('PR_pub','participation ratio','PR'),('RankMe_pub','RankMe (effective rank)','RANKME')]
rows=[]
for c,label,tg in race:
    r,lo,hi=rci_(tfh(c,P3[c].values),P3.y.values); rv=pearsonr(tfh(c,VT[c].values),VT.y.values)[0]
    xt=tfh(c,MAIN[c].values); b=np.polyfit(xt,MAIN.y.values,1); pr=np.polyval(b,tfh(c,HO[c].values)); r2=1-((HO.y.values-pr)**2).sum()/((HO.y.values-HO.y.mean())**2).sum()
    rm=pearsonr(tfh(c,MAIN[c].values),MAIN.y.values)[0]; rn=pearsonr(tfh(c,Hg[Hg['pop']=='NP'][c].values),Hg[Hg['pop']=='NP'].y.values)[0]; rf=pearsonr(tfh(c,Hg[Hg['pop']=='FAM'][c].values),Hg[Hg['pop']=='FAM'].y.values)[0]
    rows.append(dict(key=c,label=label,tag=tg,r=r,lo=lo,hi=hi,r_main=rm,r_np=rn,r_fam=rf,r_vit=rv,R2ho=r2))
    mac('HR'+tg+'R',r,'{:+.2f}'); mac('HR'+tg+'LO',lo,'{:+.2f}'); mac('HR'+tg+'HI',hi,'{:+.2f}'); mac('HR'+tg+'VIT',rv,'{:+.2f}'); mac('HR'+tg+'RSQ',r2,'{:.2f}')
RT=pd.DataFrame(rows); RT.to_csv('horserace_final.csv',index=False)

idcols=[c for c in Hg.columns if c.startswith(('dhat','G_n','dhatres','dhatpub'))]; best=max(idcols,key=lambda c: abs(pearsonr(tfh(c,P3[c].values),P3.y.values)[0]))
mac('HRBESTID',best.replace('_','\\_'),'{}'); mac('HRBESTIDR',pearsonr(tfh(best,P3[best].values),P3.y.values)[0],'{:+.2f}')

def partial(a,b,y):
    ra=a-np.polyval(np.polyfit(b,a,1),b); ry=y-np.polyval(np.polyfit(b,y,1),b); return pearsonr(ra,ry)[0]
k1=tfh('knn1_strat',P3.knn1_strat.values); bi=tfh(best,P3[best].values)
mac('HRPARTKNN',partial(k1,bi,P3.y.values),'{:+.2f}','r(kNN err, err | best ID)'); mac('HRPARTID',partial(bi,k1,P3.y.values),'{:+.2f}','r(best ID, err | kNN err)')

for k,h in (('MAIN',MAIN),('NP',Hg[Hg['pop']=='NP']),('FAM',Hg[Hg['pop']=='FAM']),('VIT',VT)):
    X=np.log(h.dhat0_n80); Y=np.log(h.dhat_n80)-X; E=h.y
    mac('SG'+k+'MEAS',pearsonr(np.log(h.dhat_n80),E)[0]); mac('SG'+k+'CEN',pearsonr(X,E)[0]); mac('SG'+k+'RES',pearsonr(Y,E)[0]); mac('SG'+k+'N',len(h),'{:d}')
mac('VITKNN',pearsonr(tfh('knn1_strat',VT.knn1_strat.values),VT.y.values)[0]); mac('VITDONE',pearsonr(np.log(VT.dhat_n1),VT.y.values)[0]); mac('VITDPUBONE',pearsonr(np.log(VT.dhatpub_n1),VT.y.values)[0])

with open('../hr_table.tex','w') as f:
    f.write('% GENERATED by readouts/manifest_readouts.py\n\\begin{table}[t]\\centering\\footnotesize\n\\caption{The horse race: Pearson $r$ between the log predictor and log top-5 error, same networks, same probe draws.  Accuracy-type predictors enter as $\\log(1-\\text{acc})$.  Pooled: the three ImageNet collections ($N='+str(len(P3))+'$), with a 95\\% bootstrap interval; held-out $R^2$: a log-linear fit on the main collection ('+str(len(MAIN))+') applied to the '+str(len(HO))+' held-out networks; ViT: the frozen family of '+str(len(VT))+'.}\n\\label{tab:horserace}\n')
    f.write('\\begin{tabular}{@{}p{3.6cm}rrrrr@{}}\\toprule\npredictor & pooled $r$ & 95\\% CI & held-out $r$ & held-out $R^2$ & ViT\\\\\\midrule\n')
    for _,r in RT.sort_values('r',key=lambda s: -s.abs()).iterrows():
        f.write(f"{r.label} & ${r.r:+.2f}$ & $[{r.lo:+.2f},{r.hi:+.2f}]$ & ${(r.r_np+r.r_fam)/2:+.2f}$ & ${r.R2ho:.2f}$ & ${r.r_vit:+.2f}$\\\\\n")
    f.write('\\bottomrule\\end{tabular}\\end{table}\n')
with open('../hr_table_main.tex','w') as f:
    keep=['knn1_strat','NC1','intr_frac_m2','dhat_n10','dhatpub_n1','dhat0_n80','NC2ang','KornR2','RankMe_pub','PR_pub']
    f.write('% GENERATED by readouts/manifest_readouts.py\n\\begin{tabular}{@{}lrrr@{}}\\toprule\npredictor & $r$, pooled & held-out $R^2$ & ViT\\\\\\midrule\n')
    for k in keep:
        r=RT[RT.key==k].iloc[0]; f.write(f"{r.label} & ${r.r:+.2f}$ & ${r.R2ho:.2f}$ & ${r.r_vit:+.2f}$\\\\\n")
    f.write('\\bottomrule\\end{tabular}\n')
print('horse race macros done', len(RT))
''',
}

if __name__ == "__main__":
    main()
