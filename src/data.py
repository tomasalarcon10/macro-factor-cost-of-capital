"""Build the monthly panel: equal-weight sector excess returns (USD) and the macro factors."""
from pathlib import Path

import numpy as np
import pandas as pd

from fetch import SECTORS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
FIRST, LAST = "2016-10", "2026-09"
FACTORS = ["MKT", "dFED", "dBANREP", "dINF_US", "dINF_CO", "OIL"]
LABELS = {"MKT": "Market excess return (SPY)", "dFED": "Change in Fed policy rate", "dBANREP": "Change in BanRep policy rate",
          "dINF_US": "Change in US inflation", "dINF_CO": "Change in Colombia inflation", "OIL": "Brent return"}


def bis(name):
    d = pd.read_csv(RAW / name).pivot(index="month", columns="country", values="value").sort_index()
    return d.interpolate(limit_area="inside")


def panel():
    px = pd.read_csv(RAW / "monthly_prices.csv", index_col=0)
    brent = pd.read_csv(RAW / "brent_month_end.csv", index_col=0)["BZ=F"]
    rates, cpi = bis("bis_policy_rates.csv"), bis("bis_cpi.csv")
    rf = (px["^IRX"] / 100 / 12).shift(1)
    ret = px.pct_change(fill_method=None)
    out = pd.DataFrame(index=ret.index)
    stocks = {}
    for s, tick in SECTORS.items():
        out[s] = ret[tick].mean(axis=1, skipna=True) - rf
        stocks.update({t: s for t in tick})
    out["MKT"] = ret["SPY"] - rf
    out["dFED"] = rates["US"].diff()
    out["dBANREP"] = rates["CO"].diff()
    out["dINF_US"] = cpi["US"].diff()
    out["dINF_CO"] = cpi["CO"].diff()
    out["OIL"] = brent.pct_change()
    out["RF"] = rf
    out = out.loc[FIRST:LAST]
    stock_ex = ret[list(stocks)].sub(rf, axis=0).loc[FIRST:LAST]
    assert len(out) == 120 and not out.isna().any().any()
    return out, stock_ex, stocks, {"interpolated_cpi": [f"{c} {m}" for c in ("US", "CO") for m in pd.read_csv(RAW / "bis_cpi.csv").query("country == @c and value != value")["month"] if FIRST <= m <= LAST]}


if __name__ == "__main__":
    p, sx, st, info = panel()
    print(p.describe().T.round(4)); print(info); print(sx.notna().sum().sort_values().head())
    print(p[["MKT"] + list(SECTORS)].corr().round(2).iloc[0])
