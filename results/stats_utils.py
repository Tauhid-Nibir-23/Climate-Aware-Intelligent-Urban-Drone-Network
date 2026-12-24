"""
Statistical helpers for paired comparisons and 95% confidence intervals.
Implemented with Python standard library and NumPy so no extra runtime dependencies
are required beyond requirements.txt.
"""
from __future__ import annotations
import math
from typing import Dict, Optional, Sequence
import numpy as np


def _betacf(a: float, b: float, x: float) -> float:
    """Evaluates continued fraction for regularized incomplete beta function."""
    max_iter = 200
    eps = 3e-14
    fpmin = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d

    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c

        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def student_t_two_sided_p(t_stat: float, df: int) -> float:
    """Exact two-sided p-value for a Student-t statistic with df degrees of freedom."""
    if df < 1:
        raise ValueError("Degrees of freedom must be >= 1.")
    x = df / (df + t_stat * t_stat)
    return min(1.0, max(0.0, betainc(0.5 * df, 0.5, x)))


def t_critical_95(df: int) -> float:
    """Two-sided 95% Student-t critical value t_{0.975, df}."""
    if df < 1:
        raise ValueError("Degrees of freedom must be >= 1.")
    lo, hi = 1.0, 100.0
    for _ in range(90):
        mid = 0.5 * (lo + hi)
        if student_t_two_sided_p(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def mean_and_ci95(values: Sequence[float]) -> Dict[str, float]:
    """Computes sample mean, sample SD, and two-sided 95% CI half-width."""
    arr = np.asarray(values, dtype=float)
    n = int(arr.size)
    if n == 0:
        raise ValueError("Cannot compute mean and CI for empty sequence.")
    mean_val = float(np.mean(arr))
    if n == 1:
        return {"n": 1, "mean": mean_val, "std": 0.0, "ci95": 0.0, "ci95_low": mean_val, "ci95_high": mean_val}
    std_val = float(np.std(arr, ddof=1))
    se = std_val / math.sqrt(n)
    half_width = t_critical_95(n - 1) * se
    return {
        "n": n,
        "mean": mean_val,
        "std": std_val,
        "ci95": half_width,
        "ci95_low": mean_val - half_width,
        "ci95_high": mean_val + half_width,
    }


def paired_t_test(baseline: Sequence[float], proposed: Sequence[float]) -> Dict[str, Optional[float]]:
    """
    Paired Student-t test on difference (proposed - baseline).
    Returns t_stat, df, p_value, mean_diff, std_diff.
    """
    x = np.asarray(baseline, dtype=float)
    y = np.asarray(proposed, dtype=float)
    if x.shape != y.shape:
        raise ValueError("Paired arrays must have identical shapes.")
    n = int(x.size)
    if n < 2:
        raise ValueError("At least 2 paired observations are required.")

    diff = y - x
    mean_diff = float(np.mean(diff))
    std_diff = float(np.std(diff, ddof=1))
    df = n - 1
    if std_diff <= 1e-12:
        return {
            "n": n,
            "df": df,
            "mean_diff": mean_diff,
            "std_diff": 0.0,
            "t_stat": None,
            "p_value": None,
        }
    t_stat = mean_diff / (std_diff / math.sqrt(n))
    p_val = student_t_two_sided_p(t_stat, df)
    return {
        "n": n,
        "df": df,
        "mean_diff": mean_diff,
        "std_diff": std_diff,
        "t_stat": float(t_stat),
        "p_value": float(p_val),
    }


def _average_ranks(abs_vals: np.ndarray) -> tuple[np.ndarray, list[int]]:
    """Assigns average ranks (1-based) to sorted/unsorted positive magnitudes and returns tie counts."""
    n = abs_vals.size
    order = np.argsort(abs_vals, kind="mergesort")
    sorted_vals = abs_vals[order]
    ranks = np.empty(n, dtype=float)
    tie_counts: list[int] = []

    i = 0
    while i < n:
        j = i + 1
        while j < n and math.isclose(sorted_vals[j], sorted_vals[i], rel_tol=0.0, abs_tol=1e-12):
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[order[k]] = avg_rank
        count = j - i
        if count > 1:
            tie_counts.append(count)
        i = j

    return ranks, tie_counts


def wilcoxon_signed_rank(baseline: Sequence[float], proposed: Sequence[float]) -> Dict[str, Optional[float | str]]:
    """
    Two-sided Wilcoxon signed-rank test on paired differences (proposed - baseline),
    dropping zero differences (`zero_method='wilcox'`).
    Uses exact sign-enumeration for m <= 16 nonzero pairs and tie-corrected normal
    approximation with continuity correction for m > 16.
    """
    x = np.asarray(baseline, dtype=float)
    y = np.asarray(proposed, dtype=float)
    if x.shape != y.shape:
        raise ValueError("Paired arrays must have identical shapes.")

    diff = y - x
    nonzero_mask = np.abs(diff) > 1e-12
    nz = diff[nonzero_mask]
    m = int(nz.size)
    if m == 0:
        return {"n_nonzero": 0, "w_stat": None, "p_value": None, "method": "identical"}

    ranks, tie_counts = _average_ranks(np.abs(nz))
    w_plus = float(np.sum(ranks[nz > 0.0]))
    total_rank_sum = 0.5 * m * (m + 1)
    w_minus = total_rank_sum - w_plus
    w_stat = min(w_plus, w_minus)

    if m <= 16:
        # Exact permutation over all 2^m equiprobable sign assignments
        sums = np.array([0.0], dtype=float)
        for r in ranks:
            sums = np.concatenate([sums, sums + r])
        extreme_count = int(np.sum((sums <= w_stat + 1e-12) | (sums >= total_rank_sum - w_stat - 1e-12)))
        p_val = min(1.0, extreme_count / float(1 << m))
        method = "exact"
    else:
        mu = 0.25 * m * (m + 1)
        tie_adj = sum(t * t * t - t for t in tie_counts) / 48.0
        var = (m * (m + 1) * (2 * m + 1)) / 24.0 - tie_adj
        if var <= 1e-12:
            return {"n_nonzero": m, "w_stat": w_stat, "p_value": None, "method": "degenerate"}
        sigma = math.sqrt(var)
        z = max(0.0, abs(w_stat - mu) - 0.5) / sigma
        p_val = math.erfc(z / math.sqrt(2.0))
        method = "asymptotic"

    return {
        "n_nonzero": m,
        "w_stat": float(w_stat),
        "p_value": float(p_val),
        "method": method,
    }
