"""Run the analysis: CAPM vs multifactor regressions by sector, diagnostics, priced premia, cost of capital, scenarios.
Writes outputs/metrics.json, outputs/regressions.txt, outputs/parity.json, outputs/app_data.json and the app."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import model as M
from data import FACTORS, LABELS, panel
from fetch import SECTORS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
ERP = 0.05
MACRO = FACTORS[1:]
SCENARIO = {"MKT": 0.0, "dFED": 0.5, "dBANREP": 1.0, "dINF_US": 0.5, "dINF_CO": 0.5, "OIL": -0.20}


def fl(x):
    return [float(v) for v in x]


def fit_dict(f):
    return {"b": fl(f["b"]), "se": fl(f["se"]), "se_w": fl(f["se_w"]), "t": fl(f["t"]), "t_w": fl(f["t_w"]), "p": fl(f["p"]), "p_w": fl(f["p_w"]),
            "r2": f["r2"], "adj_r2": f["adj_r2"], "F": f["F"], "F_p": f["F_p"], "sse": f["sse"], "ssr": f["ssr"], "sst": f["sst"], "n": f["n"], "k": f["k"]}


def main():
    OUT.mkdir(exist_ok=True)
    p, sx, stocks, info = panel()
    px = pd.read_csv(ROOT / "data" / "raw" / "monthly_prices.csv", index_col=0)
    rf_now = float(px.loc[p.index[-1], "^TNX"]) / 100
    X = p[FACTORS].values
    res, txt = {}, []
    for s in SECTORS:
        y = p[s].values
        c, f = M.ols(y, p[["MKT"]].values, ["MKT"]), M.ols(y, X, FACTORS)
        sm_c = sm.OLS(y, sm.add_constant(X)).fit()
        sm_w = sm.OLS(y, sm.add_constant(X)).fit(cov_type="HC0")
        assert np.allclose(sm_c.params, f["b"]) and np.allclose(sm_c.bse, f["se"]) and np.allclose(sm_w.bse, f["se_w"]) and np.allclose(sm_w.pvalues, 2 * __import__("scipy").stats.norm.sf(np.abs(f["t_w"])))
        txt += [f"===== {s} =====", sm.OLS(y, sm.add_constant(p[FACTORS])).fit(cov_type="HC0").summary(title=f"{s}: multifactor, White (HC0) standard errors").as_text(), ""]
        F, Fp, q = M.partial_f(y, p[["MKT"]].values, X)
        Fw, Fwp = M.wald_robust(f, list(range(2, 2 + len(MACRO))))
        lm, lmp, lmdf = M.white_test(f, X)
        scen = sum(f["b"][1 + i] * SCENARIO[k] for i, k in enumerate(FACTORS))
        res[s] = {"stocks": SECTORS[s], "capm": fit_dict(c), "multi": fit_dict(f), "partial_F": F, "partial_F_p": Fp, "q": q, "robust_F": Fw, "robust_F_p": Fwp,
                  "white_lm": lm, "white_p": lmp, "white_df": lmdf, "scenario": scen,
                  "sig_macro_classic": [k for i, k in enumerate(MACRO) if f["p"][2 + i] < 0.05], "sig_macro_white": [k for i, k in enumerate(MACRO) if f["p_w"][2 + i] < 0.05]}
    keep = [t for t in sx if sx[t].notna().sum() >= 60]
    B = []
    for t in keep:
        ok = sx[t].notna().values
        B.append(M.ols(sx[t].values[ok], X[ok])["b"][1:])
    B = np.array(B)
    lam, lam_t, lam_p = M.fama_macbeth(sx[keep].values, B)
    for s in SECTORS:
        bc, bm = res[s]["capm"]["b"][1], res[s]["multi"]["b"]
        macro_prem = 12 * sum(bm[2 + i] * lam[2 + i] for i in range(len(MACRO)))
        res[s]["ke_capm"] = rf_now + bc * ERP
        res[s]["ke_multi_beta"] = rf_now + bm[1] * ERP
        res[s]["ke_fm"] = res[s]["ke_capm"] - bc * ERP + bm[1] * ERP + macro_prem
        res[s]["macro_premium_fm"] = macro_prem
    n_tests = len(SECTORS) * len(MACRO)
    sig_w = sum(len(res[s]["sig_macro_white"]) for s in SECTORS)
    sig_c = sum(len(res[s]["sig_macro_classic"]) for s in SECTORS)
    vifs = M.vif(X)
    m = {"window": [p.index[0], p.index[-1]], "months": len(p), "factors": FACTORS, "labels": LABELS, "erp": ERP, "rf_now": rf_now, "sectors": res, "info": info,
         "vif": dict(zip(FACTORS, fl(vifs))), "corr": p[FACTORS].corr().round(6).values.tolist(),
         "fm": {"names": ["const"] + FACTORS, "lambda": fl(lam), "t": fl(lam_t), "p": fl(lam_p), "n_stocks": len(keep), "beta_sd": fl(B.std(0, ddof=1))},
         "scenario": SCENARIO, "tests": {"n_macro_tests": n_tests, "sig_white": sig_w, "sig_classic": sig_c, "expected_by_chance": 0.05 * n_tests},
         "factor_sd": dict(zip(FACTORS, fl(p[FACTORS].std()))), "sector_sd": {s: float(p[s].std()) for s in SECTORS}}
    (OUT / "metrics.json").write_text(json.dumps(m, indent=1))
    (OUT / "regressions.txt").write_text("\n".join(txt))
    subsets = [["MKT"], ["MKT", "OIL"], ["MKT", "dFED", "dBANREP"], FACTORS]
    par = {s: [{"cols": sub, **{k: v for k, v in fit_dict(M.ols(p[s].values, p[sub].values)).items()}} for sub in subsets] for s in SECTORS}
    par_extra = {s: {"partial_F": res[s]["partial_F"], "partial_F_p": res[s]["partial_F_p"], "robust_F": res[s]["robust_F"], "robust_F_p": res[s]["robust_F_p"], "scenario": res[s]["scenario"]} for s in SECTORS}
    (OUT / "parity.json").write_text(json.dumps({"fits": par, "extra": par_extra, "vif": fl(vifs)}))
    app = {"months": list(p.index), "sectors": list(SECTORS), "factors": FACTORS, "labels": LABELS,
           "Y": {s: [round(float(v), 10) for v in p[s]] for s in SECTORS}, "X": {k: [round(float(v), 10) for v in p[k]] for k in FACTORS},
           "scenario": SCENARIO, "erp": ERP, "rf_now": rf_now, "ke": {s: [res[s]["ke_capm"], res[s]["ke_fm"]] for s in SECTORS}}
    (OUT / "app_data.json").write_text(json.dumps(app))
    html = (ROOT / "app" / "index.html").read_text().replace("/*DATA*/", "const DATA = " + json.dumps(app) + ";").replace("/*OLS*/", (ROOT / "app" / "ols.js").read_text())
    (OUT / "macro_factor_explorer.html").write_text(html)
    for s in SECTORS:
        r = res[s]
        print(f"{s:18s} R2 {r['capm']['r2']:.3f}->{r['multi']['r2']:.3f} F p {r['partial_F_p']:.3f} robust {r['robust_F_p']:.3f} white {r['white_p']:.3f} ke {r['ke_capm']:.3%} {r['ke_multi_beta']:.3%} fm {r['ke_fm']:.3%} scen {r['scenario']:.3%} sig {r['sig_macro_white']}")
    print(m["tests"], m["vif"])


if __name__ == "__main__":
    main()
