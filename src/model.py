"""Plain-numpy regression toolkit (mirrored in app/ols.js and checked against statsmodels in the tests)."""
import math

import numpy as np
from scipy import stats


def ols(y, X, names=None):
    """OLS with an intercept. Returns coefficients, classic and White (HC0) standard errors, t, p and ANOVA."""
    y = np.asarray(y, float)
    X = np.column_stack([np.ones(len(y)), np.asarray(X, float).reshape(len(y), -1)])
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    e = y - X @ b
    sse = float(e @ e)
    sst = float(((y - y.mean()) ** 2).sum())
    ssr = sst - sse
    s2 = sse / (n - k)
    se = np.sqrt(np.diag(XtXi) * s2)
    meat = (X * e[:, None]).T @ (X * e[:, None])
    V_w = XtXi @ meat @ XtXi
    se_w = np.sqrt(np.diag(V_w))
    t, t_w = b / se, b / se_w
    p = 2 * stats.t.sf(np.abs(t), n - k)
    p_w = 2 * stats.t.sf(np.abs(t_w), n - k)
    F = (ssr / (k - 1)) / s2 if k > 1 else float("nan")
    return {"names": ["const"] + list(names or [f"x{i}" for i in range(1, k)]), "b": b, "se": se, "t": t, "p": p, "se_w": se_w, "t_w": t_w, "p_w": p_w,
            "n": n, "k": k, "sse": sse, "ssr": ssr, "sst": sst, "r2": ssr / sst, "adj_r2": 1 - (sse / (n - k)) / (sst / (n - 1)),
            "F": F, "F_p": float(stats.f.sf(F, k - 1, n - k)) if k > 1 else float("nan"), "s": math.sqrt(s2), "resid": e, "V_w": V_w, "XtXi": XtXi}


def partial_f(y, X_small, X_big):
    """Classic nested F test: do the extra columns of X_big add explanatory power?"""
    a, b = ols(y, X_small), ols(y, X_big)
    q = b["k"] - a["k"]
    F = ((a["sse"] - b["sse"]) / q) / (b["sse"] / (b["n"] - b["k"]))
    return F, float(stats.f.sf(F, q, b["n"] - b["k"])), q


def wald_robust(fit, idx):
    """White-robust Wald test that the coefficients in idx are all zero, reported as F = W/q."""
    bb = fit["b"][idx]
    V = fit["V_w"][np.ix_(idx, idx)]
    W = float(bb @ np.linalg.inv(V) @ bb)
    q = len(idx)
    return W / q, float(stats.f.sf(W / q, q, fit["n"] - fit["k"]))


def vif(X):
    X = np.asarray(X, float)
    out = []
    for j in range(X.shape[1]):
        r2 = ols(X[:, j], np.delete(X, j, axis=1))["r2"]
        out.append(1 / (1 - r2))
    return np.array(out)


def white_test(fit, X):
    """White's heteroskedasticity test: regress e^2 on X, X^2 and cross products; LM = n R^2."""
    X = np.asarray(X, float)
    k = X.shape[1]
    cols = [X[:, i] for i in range(k)] + [X[:, i] * X[:, j] for i in range(k) for j in range(i, k)]
    Z = np.column_stack(cols)
    aux = ols(fit["resid"] ** 2, Z)
    lm = aux["n"] * aux["r2"]
    df = aux["k"] - 1
    return lm, float(stats.chi2.sf(lm, df)), df


def fama_macbeth(R, B):
    """R: T x N excess returns, B: N x K betas. Monthly cross-sectional OLS; mean premia and t statistics."""
    lam = []
    for r in R:
        ok = ~np.isnan(r)
        lam.append(ols(r[ok], B[ok])["b"])
    lam = np.array(lam)
    m, s = lam.mean(0), lam.std(0, ddof=1)
    t = m / (s / math.sqrt(len(lam)))
    return m, t, 2 * stats.t.sf(np.abs(t), len(lam) - 1)
