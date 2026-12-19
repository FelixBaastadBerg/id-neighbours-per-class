#!/usr/bin/env python3
"""Plain-assert tests for read_id.py on synthetic clouds.  Run: python3 test_read_id.py"""
import time

import numpy as np

from read_id import format_report, kappa, neighbours, occupancy_response, read_id


# ----------------------------------------------------------------------------
# synthetic clouds
# ----------------------------------------------------------------------------
def separated_cloud(K=20, m=12, D=30, d_res=5, spacing=10.0, radius=0.5, seed=0):
    """K class means with minimum pairwise distance `spacing`; m residuals per
    class in a random d_res-dim subspace, centred, max norm `radius`.
    Returns (means-per-point M, residuals R, labels y)."""
    rng = np.random.default_rng(seed)
    mus = rng.normal(size=(K, D))
    d = np.sqrt(((mus[:, None] - mus[None]) ** 2).sum(-1))
    mus *= spacing / d[np.triu_indices(K, 1)].min()
    basis = np.linalg.qr(rng.normal(size=(D, d_res)))[0]
    R = []
    for _ in range(K):
        r = rng.normal(size=(m, d_res))
        R.append((r - r.mean(0)) @ basis.T)
    R = np.concatenate(R)
    R *= radius / np.linalg.norm(R, axis=1).max()
    y = np.repeat(np.arange(K), m)
    return mus[y], R, y


def overlap_cloud(K=10, m=30, D=20, ratio=1.0, seed=1):
    """Gaussian classes; within-class RMS radius / between-class RMS radius ~ ratio."""
    rng = np.random.default_rng(seed)
    mus = rng.normal(size=(K, D))
    y = np.repeat(np.arange(K), m)
    X = mus[y] + ratio * rng.normal(size=(K * m, D))
    return X, y


def within_between(X, y):
    K = y.max() + 1
    mus = np.array([X[y == c].mean(0) for c in range(K)])
    w = np.sqrt(((X - mus[y]) ** 2).sum(1).mean())
    b = np.sqrt(((mus - mus.mean(0)) ** 2).sum(1).mean())
    return w / b


# ----------------------------------------------------------------------------
# 1. completely separated classes
# ----------------------------------------------------------------------------
def test_separated():
    K, m = 20, 12
    M, R, y = separated_cloud(K=K, m=m)
    X = M + R
    # separation certificate: largest classmate distance < smallest foreign distance
    Dfull = np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1))
    same = y[:, None] == y[None]
    np.fill_diagonal(Dfull, np.nan)
    a_max = np.nanmax(np.where(same, Dfull, np.nan), axis=1)
    b_min = np.nanmin(np.where(~same, Dfull, np.nan), axis=1)
    assert np.all(a_max < b_min), "synthetic cloud is not separated"
    print(f"  separated cloud: K={K} m={m} N={len(y)}; max classmate dist {a_max.max():.3f} "
          f"< min foreign dist {b_min.min():.3f}")

    # P_j = 1{j <= m-1} exactly, every j up to 80
    idx, _ = neighbours(X, 80)
    Pj = (y[idx] == y[:, None]).mean(0)
    j = np.arange(1, 81)
    assert np.array_equal(Pj, (j <= m - 1).astype(float)), Pj
    ranks = [1, 2, 3, 4, 5, 6, 8, 11, 12, 16, 24, 40]
    res = read_id(X, y, ranks)
    for a, n in enumerate(ranks):
        assert res["P_n"][a] == float(n <= m - 1) and res["P_2n"][a] == float(2 * n <= m - 1)
    print("  P_j == 1{j <= m-1} exactly for j = 1..80: ok")

    # (i) 2n <= m-1: dhat_n == dhat_res_n (to 1e-10), and invariant under contraction
    low = [a for a, n in enumerate(ranks) if 2 * n <= m - 1]
    diff = np.abs(res["dhat"][low] - res["dhat_res"][low])
    assert np.all(diff <= 1e-10 * np.maximum(1, np.abs(res["dhat_res"][low]))), diff
    assert np.all(res["nq_res"][low] == len(y))
    print(f"  2n <= m-1 (n={[ranks[a] for a in low]}): max |dhat - dhat_res| = {diff.max():.1e}")
    for t in (1e-1, 1e-2, 1e-3):
        rt = read_id(M + t * R, y, [ranks[a] for a in low])
        dd = np.abs(rt["dhat"] - res["dhat"][low]) / res["dhat"][low]
        assert dd.max() < 1e-8, dd
    print("  ... and dhat_n unchanged by x -> mu + t r (t = 1e-1..1e-3) to < 1e-8 relative")

    # (iii) n >= m: dhat_n(mu + t r) -> dhat0_n as t -> 0
    hi = [a for a, n in enumerate(ranks) if n >= m]
    nh = [ranks[a] for a in hi]
    d0 = res["dhat_cen"][hi]
    assert np.all(np.isfinite(d0)) and np.all(res["nq_cen"][hi] == len(y))
    errs = []
    for t in (1e-1, 1e-2, 1e-3):
        rt = read_id(M + t * R, y, nh)
        errs.append(np.abs(rt["dhat"] - d0) / d0)
    errs = np.array(errs)
    print(f"  n >= m (n={nh}): |dhat(mu+t r) - dhat0| / dhat0")
    for t, e in zip((1e-1, 1e-2, 1e-3), errs):
        print(f"    t={t:.0e}: " + "  ".join(f"{x:.2e}" for x in e))
    # strictly decreasing, and O(t) (about 10x per decade) once t is small
    assert np.all(errs[1] < errs[0]) and np.all(errs[2] < errs[1] / 5), errs
    assert errs[2].max() < 1e-3
    # centroid-only readout undefined below m
    assert np.all(np.isnan(res["dhat_cen"][[a for a, n in enumerate(ranks) if n < m]]))

    # (ii) n <= m-1 < 2n: L_n(mu + t r) grows like log(1/t)
    band = [n for n in ranks if n <= m - 1 < 2 * n]
    ts = np.array([1e-1, 1e-2, 1e-3, 1e-4])
    Ls = np.array([read_id(M + t * R, y, band)["L"] for t in ts])
    slopes = np.diff(Ls, axis=0) / np.diff(np.log(1 / ts))[:, None]
    print(f"  band n <= m-1 < 2n (n={band}): slope of L_n in log(1/t) over successive decades")
    for k in range(len(slopes)):
        print(f"    t {ts[k]:.0e}->{ts[k + 1]:.0e}: " + "  ".join(f"{s:.6f}" for s in slopes[k]))
    dev = np.abs(slopes - 1)
    assert np.all(dev[-1] < 1e-4) and np.all(dev[-1] <= dev[0]), slopes
    assert np.all(read_id(M + 1e-4 * R, y, band)["dhat"] < 0.1)


# ----------------------------------------------------------------------------
# 2. overlapping classes: the occupancy-response identity
# ----------------------------------------------------------------------------
def test_occupancy_response():
    X, y = overlap_cloud()
    print(f"  overlap cloud: K=10 m=30 D=20, within/between RMS ratio = {within_between(X, y):.2f}")
    print(f"  {'n':>3} {'P_n-P_2n':>9} {'R':>9} {'exact':>9} {'fin.diff':>9} {'rel.err':>8} "
          f"{'h':>8} {'|R|/|dL|':>8}")
    for n in (1, 2, 5, 10, 20, 40):
        o = occupancy_response(X, y, n)
        occ_err = abs(o["occupancy"] - o["finite_difference"]) / abs(o["finite_difference"])
        print(f"  {n:>3} {o['occupancy']:>9.5f} {o['remainder']:>9.5f} {o['dL_dlog1t']:>9.5f} "
              f"{o['finite_difference']:>9.5f} {o['rel_err']:>8.1e} {o['h']:>8.1e} "
              f"{abs(o['remainder']) / abs(o['dL_dlog1t']):>8.2f}")
        assert o["swap_free"]
        assert o["rel_err"] < 1e-3, o
        assert abs(o["dL_dlog1t"] - o["dL_dlog1t_alt"]) < 1e-12, o
        assert occ_err > 0.1, o  # occupancy alone does not match
        assert abs(o["remainder"]) > 100 * abs(o["dL_dlog1t"] - o["finite_difference"])
    # the fixed step of the brief, t = e^{+-1e-4}, for comparison (kinks can bias it)
    o = occupancy_response(X, y, 10, h=1e-4)
    print(f"  (n=10 with fixed h=1e-4: rel.err {o['rel_err']:.1e}, swap_free={o['swap_free']}; "
          "a neighbour swap inside the window puts a kink into L_n)")


# ----------------------------------------------------------------------------
# 3. label shuffle
# ----------------------------------------------------------------------------
def _occ(r):
    return r["P_n"] - r["P_2n"]


def test_label_shuffle():
    X, y = overlap_cloud(seed=2)
    rng = np.random.default_rng(3)
    ranks = [1, 5, 10, 20]
    vals = np.array([_occ(read_id(X, rng.permutation(y), ranks))
                     for _ in range(50)])
    mean, se = vals.mean(0), vals.std(0, ddof=1) / np.sqrt(len(vals))
    true = read_id(X, y, ranks)
    for a, n in enumerate(ranks):
        print(f"  n={n:>2}: shuffled mean(P_n - P_2n) = {mean[a]:+.5f} +- {se[a]:.5f} (SE, 50 shuffles); "
              f"unshuffled {true['P_n'][a] - true['P_2n'][a]:+.4f}")
    assert np.all(np.abs(mean) <= 3 * se), (mean, se)


# ----------------------------------------------------------------------------
# 4. conventions
# ----------------------------------------------------------------------------
def test_conventions():
    assert abs(kappa(1) - 1.0) < 1e-15  # n = 1 is TwoNN
    # tie policy: equal distances go to the lower index; query excluded
    x = np.array([[0.0], [1.0], [-1.0], [2.0], [-2.0]])
    idx, d = neighbours(x, 4)
    assert idx[0].tolist() == [1, 2, 3, 4] and d[0].tolist() == [1, 1, 2, 2]
    # neighbours == full brute-force (distance, index) sort, far from the origin, small chunk/margin
    rng = np.random.default_rng(4)
    Xb = 1e4 + rng.normal(size=(500, 16))
    Xb[7] = Xb[3]  # a duplicate pair
    idx, d = neighbours(Xb, 40, chunk=97, margin=1)
    for i in range(len(Xb)):
        d2 = ((Xb - Xb[i]) ** 2).sum(1)
        d2[i] = np.inf
        o = np.lexsort((np.arange(len(Xb)), d2))[:40]
        assert idx[i].tolist() == o.tolist() and np.allclose(d[i], np.sqrt(d2[o]), rtol=1e-12, atol=0)
    assert idx[3, 0] == 7 and d[3, 0] == 0 and idx[7, 0] == 3
    # centroid-only readout == brute-force pooled estimator on the replicated cloud,
    # unequal classes, including ranks where only some queries qualify (n >= m_{y_i})
    rng = np.random.default_rng(5)
    sizes = np.array([4, 6, 9, 5, 7, 8])
    y = np.repeat(np.arange(len(sizes)), sizes)
    X = rng.normal(size=(len(sizes), 7))[y] + 0.3 * rng.normal(size=(len(y), 7))
    mus = np.array([X[y == c].mean(0) for c in range(len(sizes))])
    C = mus[y]  # replicated centroid cloud (exact duplicates, all tie blocks)
    ranks = [3, 5, 7, 9, 12, 16]
    res = read_id(X, y, ranks)
    _, dC = neighbours(C, 32)
    for a, n in enumerate(ranks):
        use = n >= sizes[y]
        if not use.any():
            assert np.isnan(res["dhat_cen"][a]) and res["nq_cen"][a] == 0
            continue
        L = np.mean(np.log(dC[use, 2 * n - 1]) - np.log(dC[use, n - 1]))
        assert abs(res["L_cen"][a] - L) < 1e-12, (n, res["L_cen"][a], L)
        assert res["nq_cen"][a] == use.sum()
        if L == 0:  # both shells in one centroid's copy block: the estimate diverges
            assert np.isposinf(res["dhat_cen"][a])
    # residual-only: classes with 2n <= m_c - 1 only; NaN when none qualifies
    for a, n in enumerate(ranks):
        assert res["nq_res"][a] == sizes[2 * n <= sizes - 1].sum()
        assert np.isnan(res["dhat_res"][a]) == (res["nq_res"][a] == 0)
    s = format_report(res)
    assert "unbalanced" in s and "within" in s and "from n and m alone" in s
    print("  kappa_1 = 1; ties -> lower index; neighbours == brute-force sort; centroid-only == brute force on replicated cloud "
          "(unequal classes, incl. L0 = 0 -> inf); residual/centroid query counts and NaN rules: ok")


def benchmark():
    rng = np.random.default_rng(0)
    K, m, D = 100, 20, 512
    y = np.repeat(np.arange(K), m)
    X = rng.normal(size=(K, D))[y] * 2 + rng.normal(size=(K * m, D))
    ranks = [1, 2, 5, 10, 20, 40, 80]
    t0 = time.perf_counter()
    read_id(X, y, ranks)
    t1 = time.perf_counter()
    occupancy_response(X, y, 20)
    t2 = time.perf_counter()
    print(f"  N=2000 D=512 K=100 m=20, ranks {ranks}: read_id {t1 - t0:.2f} s; "
          f"occupancy_response(n=20, 3 neighbour searches) {t2 - t1:.2f} s")


if __name__ == "__main__":
    for name, f in [("1. separated classes", test_separated),
                    ("2. overlapping classes: occupancy response", test_occupancy_response),
                    ("3. label shuffle", test_label_shuffle),
                    ("4. conventions", test_conventions),
                    ("runtime", benchmark)]:
        print(name)
        t = time.perf_counter()
        f()
        print(f"  [{time.perf_counter() - t:.2f} s]")
    print("ALL TESTS PASSED")
