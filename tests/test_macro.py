import json
import sys
from pathlib import Path

import numpy as np
import statsmodels.api as sm
from openpyxl import load_workbook
from statsmodels.stats.diagnostic import het_white
from statsmodels.stats.outliers_influence import variance_inflation_factor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import model as M  # noqa: E402
from data import FACTORS, panel  # noqa: E402
from fetch import SECTORS  # noqa: E402

MET = json.loads((ROOT / "outputs" / "metrics.json").read_text())
P, _, _, _ = panel()
X = P[FACTORS].values


def test_ols_matches_statsmodels_classic_and_white():
    for s in SECTORS:
        f = M.ols(P[s].values, X)
        c = sm.OLS(P[s].values, sm.add_constant(X)).fit()
        w = sm.OLS(P[s].values, sm.add_constant(X)).fit(cov_type="HC0")
        assert np.allclose(f["b"], c.params) and np.allclose(f["se"], c.bse) and np.allclose(f["se_w"], w.bse)
        assert np.isclose(f["r2"], c.rsquared) and np.isclose(f["adj_r2"], c.rsquared_adj) and np.isclose(f["F"], c.fvalue) and np.allclose(f["p"], c.pvalues)


def test_nested_and_robust_f_tests_match_statsmodels():
    for s in SECTORS:
        y = P[s].values
        small = sm.OLS(y, sm.add_constant(P[["MKT"]].values)).fit()
        big = sm.OLS(y, sm.add_constant(X)).fit()
        F, p, _ = M.partial_f(y, P[["MKT"]].values, X)
        Fs, ps, _ = big.compare_f_test(small)
        assert np.isclose(F, Fs) and np.isclose(p, ps)
        R = np.zeros((5, 7))
        R[np.arange(5), np.arange(2, 7)] = 1
        rob = sm.OLS(y, sm.add_constant(X)).fit(cov_type="HC0").wald_test(R, use_f=True, scalar=True)
        Fw, pw = M.wald_robust(M.ols(y, X), [2, 3, 4, 5, 6])
        assert np.isclose(Fw, float(rob.statistic)) and np.isclose(pw, float(rob.pvalue), rtol=1e-6)


def test_vif_and_white_test():
    Xc = sm.add_constant(X)
    assert np.allclose(M.vif(X), [variance_inflation_factor(Xc, j) for j in range(1, 7)])
    for s in SECTORS:
        f = M.ols(P[s].values, X)
        lm, p, _ = M.white_test(f, X)
        hw = het_white(f["resid"], Xc)
        assert np.isclose(lm, hw[0]) and np.isclose(p, hw[1])


def test_fama_macbeth_recovers_a_known_premium():
    rng = np.random.default_rng(1)
    T, N = 600, 60
    B = rng.normal(1, 0.4, (N, 1))
    R = 0.01 * B.T + rng.normal(0, 0.02, (T, N))
    lam, t, _ = M.fama_macbeth(R, B)
    assert abs(lam[1] - 0.01) < 0.003 and t[1] > 5


def test_excel_matches_python():
    wb = load_workbook(ROOT / "excel" / "87_Esqueleto_Factores_Macro.xlsx", data_only=True)
    r, e = wb["Regresion"], MET["sectors"]["Energy"]
    assert r["B3"].value == "Energía"
    for j in range(7):
        for col, key in (("B", "b"), ("C", "se"), ("F", "se_w"), ("H", "p_w")):
            assert abs(r[f"{col}{17 + j}"].value - e["multi"][key][j]) < 1e-8
        if j:
            assert abs(r[f"I{17 + j}"].value - MET["vif"][FACTORS[j - 1]]) < 1e-8
    assert abs(r["B9"].value - e["capm"]["r2"]) < 1e-8 and abs(r["B26"].value - e["multi"]["r2"]) < 1e-8
    assert abs(r["B43"].value - e["partial_F"]) < 1e-6 and abs(r["B45"].value - e["robust_F"]) < 1e-6
    assert abs(wb["Escenario"]["D12"].value - e["scenario"]) < 1e-9 and abs(wb["Costo_capital"]["B7"].value - e["ke_capm"]) < 1e-9


def test_readme_numbers_match_metrics():
    t = (ROOT / "README.md").read_text()
    s = MET["sectors"]
    e, f = s["Energy"], s["Financials"]
    for x in (f"{e['capm']['r2']:.2f}", f"{e['multi']['r2']:.2f}", f"{e['multi']['b'][6]:.2f}", f"{e['capm']['b'][1]:.2f}", f"{e['multi']['b'][1]:.2f}",
              f"{f['partial_F_p']:.3f}", f"{f['robust_F_p']:.3f}", f"{f['white_p']:.3f}", f"{e['ke_capm']:.1%}", f"{e['ke_fm']:.1%}", f"{e['scenario']:.1%}",
              f"{max(MET['vif'].values()):.2f}", str(MET["tests"]["sig_white"]), f"{MET['tests']['expected_by_chance']:.2f}", f"{MET['fm']['t'][1]:.1f}", f"{MET['rf_now']:.2%}",
              f"{s['Materials']['capm']['adj_r2']:.3f}", f"{s['Materials']['multi']['adj_r2']:.3f}"):
        assert x in t, x
