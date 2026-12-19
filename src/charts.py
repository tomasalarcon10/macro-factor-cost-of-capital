"""Charts for the macro factor study: outputs/charts/*.png and *.html."""
import json
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M  # noqa: E402
from data import FACTORS, panel  # noqa: E402
from fetch import SECTORS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"
TEAL, ORANGE, RED, LIGHT = "#00798C", "#D9822B", "#B3412E", "#7FB8C2"


def style(fig, title, subtitle=None, h=500, w=1000):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0.01, xanchor="left", y=0.96), font=dict(family="Calibri, Carlito, Arial", size=14, color=INK),
                      paper_bgcolor="white", plot_bgcolor="white", height=h, width=w, margin=dict(l=70, r=30, t=100, b=60))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    return fig


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(OUT / f"{name}.png", scale=2)


import math  # noqa: E402

from plotly.subplots import make_subplots  # noqa: E402
from scipy import stats  # noqa: E402


m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
SEC = list(SECTORS)
MAC = FACTORS[1:]
SHORT = {"MKT": "Market", "dFED": "Fed rate", "dBANREP": "BanRep rate", "dINF_US": "US inflation", "dINF_CO": "Colombia inflation", "OIL": "Brent"}


def r2_chart():
    r = m["sectors"]
    fig = go.Figure()
    fig.add_bar(y=SEC, x=[r[s]["capm"]["adj_r2"] for s in SEC], orientation="h", name="CAPM (market only)", marker_color=LIGHT)
    fig.add_bar(y=SEC, x=[r[s]["multi"]["adj_r2"] for s in SEC], orientation="h", name="Market + 5 macro factors", marker_color=TEAL,
                text=[f"macro block p = {r[s]['robust_F_p']:.3f}" for s in SEC], textposition="outside")
    style(fig, "Macro factors change the picture only for Energy",
          "Adjusted R² by sector; label = White-robust F test that the five macro coefficients are all zero", 520, 1000)
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.08, x=0), yaxis=dict(autorange="reversed"), xaxis=dict(tickformat=".0%", range=[0, 1.0]))
    save(fig, "r2_capm_vs_multifactor")


def heat():
    r = m["sectors"]
    z = [[r[s]["multi"]["t_w"][1 + j] for j in range(len(FACTORS))] for s in SEC]
    txt = [[f"<b>{v:.1f}</b>" if abs(v) > 1.98 else f"{v:.1f}" for v in row] for row in z]
    fig = go.Figure(go.Heatmap(z=z, x=[SHORT[f] for f in FACTORS], y=SEC, text=txt, texttemplate="%{text}", zmid=0, zmin=-8, zmax=8,
                               colorscale=[[0, RED], [0.5, "#F1F2F4"], [1, TEAL]], colorbar=dict(title="t (White)")))
    style(fig, "Where the macro sensitivities are: oil for Energy, almost nothing elsewhere",
          f"White-robust t statistics of the multifactor regressions; bold = significant at 5%. {m['tests']['sig_white']} of {m['tests']['n_macro_tests']} macro coefficients are, against {m['tests']['expected_by_chance']:.2f} expected by chance", 520, 1000)
    fig.update_layout(yaxis=dict(autorange="reversed"))
    save(fig, "tstat_heatmap")


def classic_white():
    r = m["sectors"]
    fig = go.Figure()
    for s in SEC:
        fig.add_scatter(x=[r[s]["partial_F_p"], r[s]["robust_F_p"]], y=[s, s], mode="lines", line=dict(color=GRID, width=6), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=[r[s]["partial_F_p"] for s in SEC], y=SEC, mode="markers", name="Classic F test", marker=dict(color=ORANGE, size=13))
    fig.add_scatter(x=[r[s]["robust_F_p"] for s in SEC], y=SEC, mode="markers", name="White-robust Wald test", marker=dict(color=TEAL, size=13),
                    text=[f"White heteroskedasticity test p = {r[s]['white_p']:.3f}" for s in SEC], hovertemplate="%{y}: %{x:.3f}<br>%{text}<extra></extra>")
    fig.add_vline(x=0.05, line=dict(color=RED, dash="dash"), annotation_text="5%", annotation_position="top")
    style(fig, "White errors change the verdict for Financials",
          "p-value of the test that the five macro factors add nothing, classic vs heteroskedasticity-robust (log scale)", 480, 1000)
    fig.update_layout(xaxis=dict(type="log", title="p-value", tickvals=[1e-18, 1e-12, 1e-6, 1e-3, 0.05, 1], ticktext=["10⁻¹⁸", "10⁻¹²", "10⁻⁶", "0.001", "0.05", "1"]), yaxis=dict(autorange="reversed"), legend=dict(orientation="h", y=1.08, x=0))
    save(fig, "classic_vs_white")


def vif_chart():
    fig = go.Figure(go.Bar(x=[SHORT[f] for f in FACTORS], y=[m["vif"][f] for f in FACTORS], marker_color=TEAL, text=[f"{m['vif'][f]:.2f}" for f in FACTORS], textposition="outside"))
    fig.add_hline(y=5, line=dict(color=ORANGE, dash="dash"), annotation_text="5: worth a look", annotation_position="top left")
    fig.add_hline(y=10, line=dict(color=RED, dash="dash"), annotation_text="10: serious", annotation_position="top left")
    c = np.array(m["corr"])
    style(fig, "No multicollinearity problem: every VIF is below 1.6",
          f"Variance inflation factors of the six regressors; the strongest pair is BanRep rate vs Colombia inflation (correlation {c[2, 4]:.2f})", 460, 1000)
    fig.update_layout(yaxis=dict(range=[0, 11], title="VIF"))
    save(fig, "vif")


def fm_chart():
    f = m["fm"]
    sd = np.array(f["beta_sd"])
    lam, t = np.array(f["lambda"][1:]) * 12 * sd, np.array(f["t"][1:])
    se = np.abs(lam / t)
    fig = go.Figure(go.Scatter(x=lam, y=[SHORT[k] for k in FACTORS], mode="markers", marker=dict(color=[TEAL if abs(v) > 1.98 else MUTED for v in t], size=13),
                               error_x=dict(type="data", array=1.96 * se, color=MUTED, thickness=2), text=[f"t = {v:.2f}, p = {p:.3f}" for v, p in zip(t, f["p"][1:])],
                               hovertemplate="%{y}: %{x:.1%} a year per 1 sd of beta<br>%{text}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=INK, width=1))
    style(fig, "Only the market is priced: no macro factor earns a significant premium",
          f"Fama-MacBeth risk premia from {f['n_stocks']} universe stocks, annualized and scaled to a one-standard-deviation difference in beta across stocks, with 95% intervals", 460, 1000)
    fig.update_layout(yaxis=dict(autorange="reversed"), xaxis=dict(tickformat=".0%", title="Annual premium for a 1-sd higher beta"))
    save(fig, "fama_macbeth_premia")


def ke_chart():
    r = m["sectors"]
    fig = go.Figure()
    for s in SEC:
        fig.add_scatter(x=[r[s]["ke_capm"], r[s]["ke_fm"]], y=[s, s], mode="lines", line=dict(color=GRID, width=6), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=[r[s]["ke_capm"] for s in SEC], y=SEC, mode="markers+text", name="CAPM", marker=dict(color=TEAL, size=13), text=[f"{r[s]['ke_capm']:.1%}" for s in SEC], textposition="top center")
    fig.add_scatter(x=[r[s]["ke_fm"] for s in SEC], y=SEC, mode="markers", name="Multifactor with estimated macro premia", marker=dict(color=ORANGE, size=13, symbol="diamond"))
    style(fig, "Adding unpriced macro premia moves Energy's cost of equity by 4 points on noise",
          f"Annual cost of equity: risk-free {m['rf_now']:.2%} (10-year Treasury) + beta × 5% equity premium, plus beta × Fama-MacBeth premium for each macro factor", 480, 1000)
    fig.update_layout(xaxis=dict(tickformat=".0%", title="Cost of equity"), yaxis=dict(autorange="reversed"), legend=dict(orientation="h", y=1.08, x=0))
    save(fig, "cost_of_equity")


def scenario_chart():
    r, sc = m["sectors"], m["scenario"]
    v = [r[s]["scenario"] for s in SEC]
    fig = go.Figure(go.Bar(y=SEC, x=v, orientation="h", marker_color=[RED if x < 0 else TEAL for x in v], text=[f"{x:.1%}" for x in v], textposition="outside"))
    style(fig, "A hawkish month with cheaper oil hits Energy hardest",
          f"Predicted one-month excess return: Fed +{sc['dFED']} pp, BanRep +{sc['dBANREP']} pp, US and Colombia inflation +{sc['dINF_US']} pp, Brent {sc['OIL']:.0%}, market flat", 480, 1000)
    fig.update_layout(yaxis=dict(autorange="reversed"), xaxis=dict(tickformat=".0%", range=[min(v) * 1.35, 0.01]))
    save(fig, "macro_scenario")


def plane_3d():
    p, _, _, _ = panel()
    y, a, b = p["Energy"].values, p["MKT"].values, p["OIL"].values
    f = M.ols(y, np.column_stack([a, b]))
    ga, gb = np.linspace(a.min(), a.max(), 25), np.linspace(b.min(), b.max(), 25)
    A, Bg = np.meshgrid(ga, gb)
    Z = f["b"][0] + f["b"][1] * A + f["b"][2] * Bg
    fig = go.Figure([go.Surface(x=A, y=Bg, z=Z, colorscale=[[0, LIGHT], [1, TEAL]], opacity=0.55, showscale=False),
                     go.Scatter3d(x=a, y=b, z=y, mode="markers", marker=dict(size=4, color=ORANGE), hovertemplate="market %{x:.1%}<br>Brent %{y:.1%}<br>Energy %{z:.1%}<extra></extra>")])
    style(fig, "Energy lives on a plane tilted by oil, not just by the market",
          f"Monthly Energy excess return vs market and Brent returns; fitted plane: {f['b'][1]:.2f} × market + {f['b'][2]:.2f} × Brent, R² {f['r2']:.2f}", 700, 1000)
    fig.update_layout(scene=dict(xaxis=dict(title="Market", tickformat=".0%"), yaxis=dict(title="Brent", tickformat=".0%"), zaxis=dict(title="Energy", tickformat=".0%"),
                                 camera=dict(eye=dict(x=1.6, y=-1.5, z=0.8))), margin=dict(l=10, r=10, t=100, b=10))
    save(fig, "energy_plane_3d")


if __name__ == "__main__":
    for fn in (r2_chart, heat, classic_white, vif_chart, fm_chart, ke_chart, scenario_chart, plane_3d):
        fn()
