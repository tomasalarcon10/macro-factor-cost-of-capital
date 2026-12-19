"""Download the monthly data on your own computer (under a minute):

    pip install yfinance pandas
    python src/fetch.py

Prices: the US-listed (USD) companies of my 85-stock universe, grouped by sector, plus SPY, Brent crude futures
(BZ=F), the 10-year Treasury yield (^TNX) and the 13-week T-bill yield (^IRX), from Yahoo Finance.
Macro: central bank policy rates (Fed and Banco de la Republica) and consumer price inflation (United States and
Colombia) from the Bank for International Settlements data portal (stats.bis.org).
Brent is taken from daily prices (last close of each month), because Yahoo's monthly Brent bars skip the months
when the futures contract rolls.
Writes data/raw/monthly_prices.csv, data/raw/brent_month_end.csv, data/raw/bis_policy_rates.csv and data/raw/bis_cpi.csv.
"""
import io
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SECTORS = {
    "Technology": ["AAPL", "NVDA", "MSFT", "IBM", "INTC", "ORCL", "SAP", "TSM", "SONY", "ASML"],
    "Financials": ["JPM", "V", "MA", "C", "AXP", "WFC", "GS", "MS", "BAC", "CIB", "AVAL", "HSBC", "SAN", "BBVA", "MUFG", "HDB", "BRK-A"],
    "Energy": ["XOM", "CVX", "PBR", "EC", "SHEL", "TTE", "BP"],
    "Healthcare": ["PFE", "AZN", "NVS", "NVO"],
    "Communication": ["GOOGL", "META", "DIS", "NFLX", "AMX"],
    "Consumer cyclical": ["AMZN", "TSLA", "MELI", "BABA", "TM"],
    "Materials": ["BHP", "VALE"],
}
MARKET = ["SPY", "BZ=F", "^TNX", "^IRX"]
START, END = "2015-06-01", "2026-12-01"
BIS = "https://stats.bis.org/api/v1/data/{flow}/{key}/all?startPeriod=2015-01&format=csv"


def bis(flow, key):
    req = urllib.request.Request(BIS.format(flow=flow, key=key), headers={"User-Agent": "Mozilla/5.0", "Accept": "text/csv"})
    with urllib.request.urlopen(req, timeout=60) as r:
        df = pd.read_csv(io.StringIO(r.read().decode("utf-8")))
    cols = {c.upper(): c for c in df.columns}
    out = df[[cols["REF_AREA"], cols["TIME_PERIOD"], cols["OBS_VALUE"]]]
    out.columns = ["country", "month", "value"]
    return out


def main():
    import yfinance as yf

    RAW.mkdir(parents=True, exist_ok=True)
    tickers = sorted({t for v in SECTORS.values() for t in v}) + MARKET
    px = yf.download(tickers, start=START, end=END, interval="1mo", auto_adjust=True, progress=False)["Close"]
    px.index = pd.to_datetime(px.index).to_period("M").astype(str)
    px.to_csv(RAW / "monthly_prices.csv")
    b = yf.download("BZ=F", start=START, end=END, auto_adjust=True, progress=False)["Close"]["BZ=F"].dropna().resample("ME").last()
    b.index = b.index.to_period("M").astype(str)
    b.index.name = "month"
    b.to_csv(RAW / "brent_month_end.csv")
    print(f"saved monthly_prices.csv {px.shape}; missing columns: {[t for t in tickers if t not in px or px[t].isna().all()]}")
    for flow, key, name in (("WS_CBPOL", "M.US+CO", "bis_policy_rates.csv"), ("WS_LONG_CPI", "M.US+CO.771", "bis_cpi.csv")):
        d = bis(flow, key)
        d.to_csv(RAW / name, index=False)
        print(f"saved {name}: {len(d)} rows, last month {d['month'].max()}")


if __name__ == "__main__":
    main()
