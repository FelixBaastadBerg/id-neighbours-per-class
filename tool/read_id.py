#!/usr/bin/env python3
"""read_id: a runnable version of the paper's reporting rule (Section 4.3, the box).

Given a labelled cloud (features X of shape (N, D), labels y) and a list of
ranks n, it reports the measured two-shell estimate beside the two deleted
estimates of the paper (residuals only, class means only), so that a reader can see which geometry the number reports.

Conventions (Equation 2 in Section 1; Equation 3 in Section 3)
--------------------------------------------------------------
* Decomposition: x_i = mu_{y_i} + r_i, with mu_c the *empirical* mean of class c
  in the given features, so the residuals of each class sum to zero.
* D_{i,(k)} is the Euclidean distance from x_i to its k-th nearest neighbour in
  the pooled cloud, the query itself excluded.
* Two-shell estimator (the two-shell moment form of GRIDE with n2 = 2 n1):
      L_n  = (1/N) sum_i log( D_{i,(2n)} / D_{i,(n)} ),
      dhat_n = kappa_n / L_n,   kappa_n = psi(2n) - psi(n).
  At n = 1, kappa_1 = 1 and this is the maximum-likelihood (moment) form of TwoNN.
* Residual-only estimate dhat^res_n: the same estimator run inside each class's
  residual cloud {r_i : y_i = c} (distances within the class only, query
  excluded); the per-query log gaps are pooled over classes and
  dhat^res_n = kappa_n / mean. A class enters only if 2n <= m_c - 1 (both
  shells exist inside it). NaN if no class qualifies; otherwise the number of
  queries used is reported.
* Centroid-only estimate dhat^0_n: every point replaced by its class mean (class c
  contributes m_c copies) and the pooled estimator run on that cloud. A query's
  m_{y_i} - 1 own copies sit at distance 0, so only queries with n >= m_{y_i}
  are used (for equal classes: defined iff n >= m); NaN where no query
  qualifies, or where a used query still reads distance 0 (coincident class
  means). It is computed exactly from the K x K centroid distances with
  multiplicities, which equals running the pooled estimator on the replicated
  cloud.
* Shell occupancy P_j = fraction of queries whose j-th neighbour in the pooled
  cloud carries the query's label. P_n and P_2n are reported.

Both readouts are interventions on the cloud with the estimator held fixed:
dhat^res deletes the class means (keeps only residuals, one class at a time),
dhat^0 deletes every residual. Neither is a fit. Which of the two the measured
dhat_n follows says which geometry the number reports.

The regime labels printed by the CLI ("residual reading" for 2n <= m-1,
"straddling" for n <= m-1 < 2n, "centroid reading" for n >= m) are the three
regimes of Corollary 1 ("three regimes under complete separation", Appendix A.3). They are
assigned from n and m alone. They are exact only for completely separated
classes. Under overlap, by Lemma 1 ("intruder identity"), D_{i,(k)} =
max(a_i(k - I_i(k)), b_i(I_i(k))), so which reading a query is in depends on
its intruder counts I_i(n), I_i(2n), not on n/m alone; P_n and P_2n summarise
those counts.

Tie policy
----------
Neighbours are ordered by (distance, index): among exactly equal distances the
point with the lower row index comes first (a fixed index order, as in the
proofs appendix). Candidates are preselected with a centred Gram-matrix search
(np.argpartition, `margin` spare neighbours), their distances are then
recomputed exactly as ||x_i - x_k|| from coordinate differences and sorted with
a stable lexicographic sort. If the Gram rounding bound cannot certify that no
non-candidate is at least as close as the k-th neighbour (for example, blocks of
duplicate points), that row falls back to an exact full sort. The *values*
D_{i,(k)} never depend on the tie policy; the occupancies P_j and the pair
terms of `occupancy_response` do.

Occupancy response
------------------
Along x_i(t) = mu_{y_i} + t r_i, with F_w = (1/N) sum_i sum_j w_j log D_{i,(j)}
and sum_j w_j = 0, for almost every t (no tie at a read rank):
    dF_w / dlog(1/t) = - sum_j w_j P_j + R,
    R = -(1/N) sum_i sum_j w_j (1 - Z_ij) theta_ij,
    theta_ij = <v, v - dmu> / ||v||^2,
v = x_i - x_k for the rank-j neighbour k of i, dmu = mu_{y_i} - mu_{y_k}, and
Z_ij = 1 if k is a classmate. Equivalently
    dF_w / dlog(1/t) = (1/N) sum_i sum_j w_j (1 - Z_ij) <v, dmu> / ||v||^2.
For the two-shell estimator w_{2n} = +1, w_n = -1, F_w = L_n and the occupancy
term is P_n - P_2n. This is the paper's Theorem 1 ("what moves the estimate"; Section 3.3,
general form and proof in Appendix A.2), with the derivative taken in tau = log(1/t).

Dependencies: numpy and scipy only.
"""
from __future__ import annotations

import argparse
import sys
import time
import warnings

import numpy as np
from scipy.special import digamma

__all__ = [
    "kappa",
    "neighbours",
    "read_id",
    "occupancy_response",
    "regime",
    "format_report",
]

_EPS = np.finfo(np.float64).eps
_BLOCK_ELEMS = 1 << 22  # elements per temporary (B, k, D) difference block (32 MB)


# ----------------------------------------------------------------------------
# basic pieces
# ----------------------------------------------------------------------------
def kappa(n):
    """kappa_n = psi(2n) - psi(n); kappa_1 = 1 (TwoNN)."""
    n = np.asarray(n, dtype=np.float64)
    return digamma(2.0 * n) - digamma(n)


def _prepare(features, labels):
    """Validate input; return float64 X (N, D), integer codes y, class sizes."""
    X = np.asarray(features)
    if X.ndim == 1:
        X = X[:, None]
    if X.ndim > 2:
        X = X.reshape(X.shape[0], -1)
    X = np.ascontiguousarray(X, dtype=np.float64)
    lab = np.asarray(labels).reshape(-1)
    if lab.shape[0] != X.shape[0]:
        raise ValueError(f"features have {X.shape[0]} rows but labels have {lab.shape[0]}")
    if X.shape[0] < 3:
        raise ValueError("need at least 3 points")
    if not np.all(np.isfinite(X)):
        raise ValueError("features contain NaN or inf")
    _, y = np.unique(lab, return_inverse=True)
    y = y.astype(np.int64).reshape(-1)
    sizes = np.bincount(y)
    return X, y, sizes


def _class_means(X, y, K):
    """Empirical class means, shape (K, D)."""
    sums = np.zeros((K, X.shape[1]))
    np.add.at(sums, y, X)
    return sums / np.bincount(y, minlength=K)[:, None]


def _sqdist_to(X, rows, cols):
    """Exact squared distances ||X[rows[b]] - X[cols[b, j]]||^2 from differences.

    rows: (B,) int, cols: (B, k) int. Processed in blocks to bound memory.
    """
    B, k = cols.shape
    out = np.empty((B, k))
    step = max(1, int(_BLOCK_ELEMS // max(1, k * X.shape[1])))
    for b0 in range(0, B, step):
        b1 = min(B, b0 + step)
        diff = X[rows[b0:b1], None, :] - X[cols[b0:b1]]
        out[b0:b1] = np.einsum("ijk,ijk->ij", diff, diff)
    return out


def neighbours(X, k, chunk=2048, margin=8):
    """k nearest neighbours of every point of X (query excluded), Euclidean.

    Returns (idx, dist), both (N, k): idx[i, j-1] is the index of the j-th
    neighbour of x_i and dist[i, j-1] = D_{i,(j)}. Rows are ordered by
    (distance, index), so exact ties go to the lower index. Brute force, `chunk`
    query rows at a time (memory ~ chunk * N * 8 bytes); fine up to N ~ 2e4.
    """
    X = np.ascontiguousarray(X, dtype=np.float64)
    N, D = X.shape
    k = int(k)
    if not 1 <= k <= N - 1:
        raise ValueError(f"k={k} must satisfy 1 <= k <= N-1={N - 1}")
    Xc = X - X.mean(axis=0)  # centring reduces Gram-trick cancellation
    sq = np.einsum("ij,ij->i", Xc, Xc)
    norms = np.sqrt(sq)
    nmax = norms.max()
    kk = min(N - 1, k + int(margin))
    tolc = (D + 8) * _EPS  # rounding bound of the Gram trick, relative to (|x_i|+|x_k|)^2
    idx_out = np.empty((N, k), dtype=np.int64)
    d_out = np.empty((N, k))
    allcols = np.arange(N)
    for s in range(0, N, int(chunk)):
        e = min(N, s + int(chunk))
        B = e - s
        rows = np.arange(s, e)
        G = sq[s:e, None] + sq[None, :] - 2.0 * (Xc[s:e] @ Xc.T)
        G[np.arange(B), rows] = np.inf
        if kk < N - 1:
            cand = np.argpartition(G, kk - 1, axis=1)[:, :kk]
            gthr = np.take_along_axis(G, cand, axis=1).max(axis=1)
        else:  # every other point is a candidate
            cand = np.argpartition(G, N - 2, axis=1)[:, : N - 1]
            gthr = np.full(B, np.inf)
        del G
        d2 = _sqdist_to(X, rows, cand)
        order = np.lexsort((cand, d2), axis=-1)
        cand = np.take_along_axis(cand, order, axis=1)[:, :k]
        d2 = np.take_along_axis(d2, order, axis=1)[:, :k]
        tau2 = d2[:, -1]
        tol = tolc * (norms[s:e] + nmax) ** 2
        unsafe = ~(gthr - tol > tau2 * (1.0 + tolc))
        for b in np.flatnonzero(unsafe):  # exact full sort for this row
            i = s + b
            d2all = _sqdist_to(X, np.array([i]), allcols[None, :])[0]
            d2all[i] = np.inf
            o = np.lexsort((allcols, d2all))[:k]
            cand[b] = o
            d2[b] = d2all[o]
        idx_out[s:e] = cand
        d_out[s:e] = np.sqrt(d2)
    return idx_out, d_out


def regime(n, m):
    """Regime of rank n for class size m, from n and m alone.

    'residual reading' if 2n <= m-1, 'straddling' if n <= m-1 < 2n,
    'centroid reading' if n >= m (Corollary 1, "three regimes under complete
    separation"; exact only for separated classes).
    """
    if 2 * n <= m - 1:
        return "residual reading"
    if n <= m - 1:
        return "straddling"
    return "centroid reading"


# ----------------------------------------------------------------------------
# the two readouts
# ----------------------------------------------------------------------------
def _residual_readout(X, y, sizes, ranks, chunk):
    """Pooled log gaps inside each class's residual cloud (classes with 2n <= m_c-1)."""
    s = np.zeros(len(ranks))
    cnt = np.zeros(len(ranks), dtype=np.int64)
    zero = np.zeros(len(ranks), dtype=bool)
    for c, mc in enumerate(sizes):
        ok = 2 * ranks <= mc - 1
        if not ok.any():
            continue
        Xc = X[y == c]
        Rc = Xc - Xc.mean(axis=0)
        _, dc = neighbours(Rc, int(2 * ranks[ok].max()), chunk=chunk)
        for a in np.flatnonzero(ok):
            n = ranks[a]
            d1, d2 = dc[:, n - 1], dc[:, 2 * n - 1]
            if np.any(d1 == 0):
                zero[a] = True
                continue
            s[a] += np.sum(np.log(d2) - np.log(d1))
            cnt[a] += mc
    with np.errstate(invalid="ignore", divide="ignore"):
        L = np.where(cnt > 0, s / np.maximum(cnt, 1), np.nan)
    L[zero] = np.nan  # duplicate points inside a class: undefined
    return L, cnt


def _centroid_readout(X, y, sizes, ranks):
    """Pooled estimator on the cloud with every residual deleted, exact.

    Query i (class a) sees m_a - 1 own copies at distance 0, then the other
    class means b at D_ab, each with multiplicity m_b. Only queries with
    n >= m_a (and 2n <= N-1) are used.
    """
    K = len(sizes)
    N = int(sizes.sum())
    mus = _class_means(X, y, K)
    s = np.zeros(len(ranks))
    cnt = np.zeros(len(ranks), dtype=np.int64)
    zero = np.zeros(len(ranks), dtype=bool)
    for a in range(K):
        d = np.sqrt(np.einsum("ij,ij->i", mus - mus[a], mus - mus[a]))
        others = np.delete(np.arange(K), a)
        order = np.argsort(d[others], kind="stable")
        vals = d[others][order]
        cum = np.cumsum(sizes[others][order])
        ma = sizes[a]
        for r, n in enumerate(ranks):
            if n < ma or 2 * n > N - 1:
                continue
            d1 = vals[np.searchsorted(cum, n - ma + 1, side="left")]
            d2 = vals[np.searchsorted(cum, 2 * n - ma + 1, side="left")]
            if d1 == 0:
                zero[r] = True
                continue
            s[r] += ma * (np.log(d2) - np.log(d1))
            cnt[r] += ma
    with np.errstate(invalid="ignore", divide="ignore"):
        L = np.where(cnt > 0, s / np.maximum(cnt, 1), np.nan)
    L[zero] = np.nan  # coincident class means: a used query reads distance 0
    return L, cnt


def read_id(features, labels, ranks, metric="euclidean", chunk=2048):
    """Measured estimate and both readouts at each rank.

    Parameters
    ----------
    features : (N, D) array.  labels : (N,) array of class labels (any dtype).
    ranks : iterable of positive ints n.  metric : only 'euclidean' (the paper's).
    chunk : query rows per brute-force block.

    Returns a dict of numpy arrays aligned with `ranks`:
      'n', 'n_over_m' (n / median class size), 'P_n', 'P_2n',
      'L' (L_n), 'dhat' (kappa_n / L_n),
      'dhat_res', 'L_res', 'nq_res' (queries pooled; classes with 2n <= m_c-1),
      'dhat_cen', 'L_cen', 'nq_cen' (queries with n >= m_{y_i}),
      'frac_within', 'frac_straddle', 'frac_beyond' (share of queries whose own
      class size puts rank n in each regime),
    and scalars 'N', 'D', 'K', 'm' (median class size), 'class_sizes'.

    The readouts are interventions on the cloud with the estimator held fixed:
    dhat_res deletes the class means, dhat_cen deletes the residuals. NaN marks
    an undefined cell (rank 2n > N-1, no qualifying class/query, or a read
    distance of zero from duplicate points). L = 0 gives dhat = inf (the
    estimator diverges, e.g. equidistant class means above m).

    Under overlap, which reading a query is in depends on its intruder counts
    (Lemma "intruder identity"), not on n/m alone; P_n and P_2n show them.
    Neighbour lists are computed once up to 2 * max(ranks) and reused.
    """
    if metric != "euclidean":
        raise ValueError("only metric='euclidean' is implemented (the paper's convention)")
    X, y, sizes = _prepare(features, labels)
    N, D = X.shape
    K = len(sizes)
    ranks = np.asarray([int(r) for r in np.atleast_1d(ranks)], dtype=np.int64)
    if ranks.size == 0 or ranks.min() < 1:
        raise ValueError("ranks must be positive integers")
    m = float(np.median(sizes))
    kmax = int(min(2 * ranks.max(), N - 1))
    idx, dist = neighbours(X, kmax, chunk=chunk)
    Z = y[idx] == y[:, None]  # (N, kmax): j-th neighbour is a classmate

    R = len(ranks)
    P_n = np.full(R, np.nan)
    P_2n = np.full(R, np.nan)
    L = np.full(R, np.nan)
    for a, n in enumerate(ranks):
        if n <= kmax:
            P_n[a] = Z[:, n - 1].mean()
        if 2 * n <= kmax:
            P_2n[a] = Z[:, 2 * n - 1].mean()
            d1, d2 = dist[:, n - 1], dist[:, 2 * n - 1]
            if np.any(d1 == 0):
                warnings.warn(f"n={n}: duplicate points give D_(n)=0; dhat set to NaN")
            else:
                L[a] = np.mean(np.log(d2) - np.log(d1))

    L_res, nq_res = _residual_readout(X, y, sizes, ranks, chunk)
    L_cen, nq_cen = _centroid_readout(X, y, sizes, ranks)
    kap = kappa(ranks)
    with np.errstate(divide="ignore", invalid="ignore"):
        dhat = kap / L
        dres = kap / L_res
        dcen = kap / L_cen

    q = sizes[y]  # own class size of every query
    fw = np.array([np.mean(2 * n <= q - 1) for n in ranks])
    fb = np.array([np.mean(n >= q) for n in ranks])
    return {
        "n": ranks,
        "n_over_m": ranks / m,
        "P_n": P_n,
        "P_2n": P_2n,
        "L": L,
        "dhat": dhat,
        "dhat_res": dres,
        "L_res": L_res,
        "nq_res": nq_res,
        "dhat_cen": dcen,
        "L_cen": L_cen,
        "nq_cen": nq_cen,
        "frac_within": fw,
        "frac_straddle": 1.0 - fw - fb,
        "frac_beyond": fb,
        "N": np.int64(N),
        "D": np.int64(D),
        "K": np.int64(K),
        "m": np.float64(m),
        "class_sizes": sizes,
    }


# ----------------------------------------------------------------------------
# occupancy response
# ----------------------------------------------------------------------------
def _L_n(X, n, chunk):
    _, d = neighbours(X, 2 * n, chunk=chunk)
    return float(np.mean(np.log(d[:, 2 * n - 1]) - np.log(d[:, n - 1])))


def occupancy_response(features, labels, n, h=None, chunk=2048):
    """Exact derivative of L_n along x_i(t) = mu_{y_i} + t r_i at t = 1.

    With w_{2n} = +1, w_n = -1 (so F_w = L_n):
        dL_n / dlog(1/t) = (P_n - P_2n) + R,
        R = -(1/N) sum_i [ (1 - Z_{i,2n}) theta_{i,2n} - (1 - Z_{i,n}) theta_{i,n} ],
        theta_ij = <v, v - dmu> / ||v||^2  (v = x_i - x_k, dmu = mu_{y_i} - mu_{y_k}),
    valid when no read rank is tied (almost every t). theta_ij is
    d log ||v|| / d log t for that pair; classmate pairs have theta = 1, which is
    where the occupancy term comes from.

    Finite-difference check: (L_n(e^{-h}) - L_n(e^{h})) / 2h with neighbours
    recomputed at both t. L_n is continuous but only piecewise smooth in t: it
    has a kink wherever a read neighbour swaps with an adjacent rank, and in
    dense shells such swaps occur inside a window of h = 1e-4 (a few per
    thousand queries), which biases the check by ~1e-3 relative. With h=None
    (default) the step is chosen so that, to first order, no swap at ranks
    n, 2n can occur in the window: h = 0.5 * min |log D_(j+1)/D_(j)| /
    |theta_(j+1) - theta_(j)| over adjacent pairs at the read ranks, clipped to
    [1e-8, 1e-4]. Distances are recomputed from coordinate differences, so steps
    this small are accurate. Pass h explicitly to override.

    Returns a dict with 'occupancy' (P_n - P_2n), 'remainder' (R), 'dL_dlog1t'
    (their sum), 'dL_dlog1t_alt' (the equivalent form
    (1/N) sum w_j (1 - Z) <v, dmu>/||v||^2), 'finite_difference', 'rel_err'
    (exact vs finite difference), 'h' (step used), 'swap_free' (whether the
    first-order certificate holds at that h), 'dlogd_dlog1t' (= -dL/L_n, the
    response of log dhat_n), 'L', 'P_n', 'P_2n', 'n'.
    """
    X, y, sizes = _prepare(features, labels)
    N = X.shape[0]
    n = int(n)
    if n < 1 or 2 * n > N - 1:
        raise ValueError(f"need 1 <= n and 2n <= N-1 (N={N}), got n={n}")
    M = _class_means(X, y, len(sizes))[y]
    Rr = X - M
    kq = min(2 * n + 1, N - 1)
    idx, dist = neighbours(X, kq, chunk=chunk)

    J = sorted({j for j in (n - 1, n, n + 1, 2 * n - 1, 2 * n, 2 * n + 1) if 1 <= j <= kq})
    Zs, th, cz = {}, {}, {}
    for j in J:
        nb = idx[:, j - 1]
        v = X - X[nb]
        vv = np.einsum("ij,ij->i", v, v)
        Zs[j] = y[nb] == y
        th[j] = np.einsum("ij,ij->i", v, Rr - Rr[nb]) / vv  # <v, v - dmu>/|v|^2
        cz[j] = np.einsum("ij,ij->i", v, M - M[nb]) / vv  # <v, dmu>/|v|^2
    P_n, P_2n = Zs[n].mean(), Zs[2 * n].mean()
    occ = P_n - P_2n
    rem = -np.mean((~Zs[2 * n]) * th[2 * n] - (~Zs[n]) * th[n])
    exact = occ + rem
    alt = np.mean((~Zs[2 * n]) * cz[2 * n] - (~Zs[n]) * cz[n])
    L0 = float(np.mean(np.log(dist[:, 2 * n - 1]) - np.log(dist[:, n - 1])))

    # adjacent-rank pairs whose swap would put a kink into D_(n) or D_(2n)
    logd = np.log(dist)
    pairs = {(j - 1, j) for j in (n, 2 * n) if j - 1 >= 1} | {(j, j + 1) for j in (n, 2 * n) if j + 1 <= kq}
    gap = np.concatenate([logd[:, b - 1] - logd[:, a - 1] for a, b in sorted(pairs)])
    rate = np.concatenate([np.abs(th[b] - th[a]) for a, b in sorted(pairs)])
    with np.errstate(divide="ignore"):
        hmax = float(np.min(np.where(rate > 0, gap / rate, np.inf)))
    if h is None:
        h = float(np.clip(0.5 * hmax, 1e-8, 1e-4))
    swap_free = bool(h < hmax)

    Lp = _L_n(M + np.exp(h) * Rr, n, chunk)
    Lm = _L_n(M + np.exp(-h) * Rr, n, chunk)
    fd = (Lm - Lp) / (2.0 * h)

    return {
        "n": n,
        "h": h,
        "swap_free": swap_free,
        "L": L0,
        "P_n": float(P_n),
        "P_2n": float(P_2n),
        "occupancy": float(occ),
        "remainder": float(rem),
        "dL_dlog1t": float(exact),
        "dL_dlog1t_alt": float(alt),
        "finite_difference": float(fd),
        "rel_err": float(abs(exact - fd) / max(abs(fd), 1e-300)),
        "dlogd_dlog1t": float(-exact / L0),
    }


# ----------------------------------------------------------------------------
# report
# ----------------------------------------------------------------------------
def _f(x, w=9, p=3):
    if x is None or np.isnan(x):
        return f"{'nan':>{w}}"
    if np.isinf(x):
        return f"{'inf' if x > 0 else '-inf':>{w}}"
    return f"{x:>{w}.{p}f}"


def format_report(res):
    """Text table plus one reading per rank (readings from n and m only)."""
    sizes = res["class_sizes"]
    m = float(res["m"])
    balanced = sizes.min() == sizes.max()
    out = []
    out.append(
        f"N={int(res['N'])}  D={int(res['D'])}  K={int(res['K'])}  m (median class size)={m:g}  "
        f"class sizes min/max={sizes.min()}/{sizes.max()}"
        + ("  (balanced)" if balanced else f"  (unbalanced; min/max={sizes.min() / sizes.max():.2f})")
    )
    out.append(
        "estimator: dhat_n = kappa_n / L_n, kappa_n = psi(2n)-psi(n); Euclidean; query excluded; "
        "ties -> lower index"
    )
    hdr = (
        f"{'n':>5} {'n/m':>6} {'P_n':>7} {'P_2n':>7} {'dhat':>9} {'dhat_res':>9} {'(nq)':>7} "
        f"{'dhat_cen':>9} {'(nq)':>7}"
    )
    out.append(hdr)
    out.append("-" * len(hdr))
    for a, n in enumerate(res["n"]):
        out.append(
            f"{n:>5d} {res['n_over_m'][a]:>6.2f} {_f(res['P_n'][a], 7)} {_f(res['P_2n'][a], 7)} "
            f"{_f(res['dhat'][a])} {_f(res['dhat_res'][a])} {res['nq_res'][a]:>7d} "
            f"{_f(res['dhat_cen'][a])} {res['nq_cen'][a]:>7d}"
        )
    out.append("")
    for a, n in enumerate(res["n"]):
        reg = regime(n, m)
        if reg == "residual reading":
            txt = (f"2n <= m-1: both shells inside the class if separated; compare dhat={_f(res['dhat'][a], 0)}"
                   f" with dhat_res={_f(res['dhat_res'][a], 0)}")
        elif reg == "straddling":
            txt = ("n <= m-1 < 2n: inner shell inside the class, outer outside; neither readout applies "
                   "(separated limit: dhat -> 0 as residuals shrink)")
        else:
            txt = (f"n >= m: both shells beyond the class; compare dhat={_f(res['dhat'][a], 0)}"
                   f" with dhat_cen={_f(res['dhat_cen'][a], 0)}")
        line = f"n={n:<4d} {reg}: {txt}"
        if not balanced:
            line += (f"  [queries by own class size: {100 * res['frac_within'][a]:.0f}% within / "
                     f"{100 * res['frac_straddle'][a]:.0f}% straddling / {100 * res['frac_beyond'][a]:.0f}% beyond]")
        out.append(line)
    out.append("")
    out.append(
        "Readings are assigned from n and m alone (not from the estimates) and are exact only for "
        "completely separated classes. Under overlap a query's reading depends on its intruder counts "
        "(P_n, P_2n show how often each shell holds a classmate), not on n/m alone."
    )
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Two-shell ID estimate with residual-only and centroid-only readouts."
    )
    ap.add_argument("features", help=".npy array (N, D)")
    ap.add_argument("labels", help=".npy array (N,)")
    ap.add_argument("--ranks", type=int, nargs="+", default=[1, 2, 5, 10, 20, 40, 80])
    ap.add_argument("--chunk", type=int, default=2048)
    a = ap.parse_args(argv)
    X = np.load(a.features)
    y = np.load(a.labels, allow_pickle=False)
    t0 = time.perf_counter()
    res = read_id(X, y, a.ranks, chunk=a.chunk)
    print(format_report(res))
    print(f"\n[{time.perf_counter() - t0:.2f} s]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
