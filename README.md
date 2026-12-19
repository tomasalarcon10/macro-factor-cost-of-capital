# Macro Factors vs CAPM: What Explains Sector Returns Beyond Beta?

**Which macro variables explain sector returns beyond the market beta: the Banco de la Republica and Fed policy rates, inflation, oil?** This project builds seven equal-weight sector portfolios from the US-listed (USD) companies of my 85-stock universe. Over 120 months (October 2016 to September 2026) it regresses each sector's excess return on the market alone (CAPM) and on the market plus five macro factors:
- the change in the Fed policy rate;
- the change in the BanRep policy rate;
- the change in US inflation;
- the change in Colombian inflation;
- the Brent return.

The regressions are run in Python with statsmodels and rebuilt in Excel with LINEST (ESTIMACION.LINEAL), reporting p-values, ANOVA tables, nested F tests, VIFs, White heteroskedasticity-robust (HC0) standard errors, macro scenarios and a cost-of-equity comparison.

All numbers come from `outputs/metrics.json`.

![R2 CAPM vs multifactor](outputs/charts/r2_capm_vs_multifactor.png)

## Answer

1. **Oil explains Energy; for every other sector the macro factors add little.**
   - Energy's R² jumps from 0.20 (CAPM) to 0.65.
   - Brent carries a beta of 0.43 (White t = 7.0): a 10% oil move is worth about 4.3% on the sector in the same month.
   - Controlling for oil, Energy's market beta falls from 0.75 to 0.50. Part of what CAPM calls market risk in Energy is oil risk.
2. **The macro block adds something in four sectors, a lot only in Energy.**
   - With the White-robust Wald test, the five macro factors are jointly significant for Energy, Healthcare and Communication, and not for Technology, Consumer cyclical, Materials or Financials.
   - In Materials the R² rises with five extra regressors, but the adjusted R² falls from 0.156 to 0.148: the extra variables fit noise.
3. **White errors change the verdict for Financials.**
   - The classic nested F test says the macro block matters (p = 0.016).
   - Financials' residuals are clearly heteroskedastic (White test p = 0.001). With robust errors the same test gives p = 0.213.
   - Brent stays significant on its own (beta 0.11, robust p 0.02), which fits banks with energy-heavy loan books and oil-exporting home markets.
4. **Be careful with the remaining "significant" macro coefficients.**
   - With robust errors, 6 of the 35 macro coefficients are significant at 5%; about 1.75 would be by chance alone.
   - The two in Healthcare (BanRep rate and Colombian inflation, for four non-Colombian drug makers) and the Colombian-inflation one in Communication have no clear economic story. Energy's positive BanRep coefficient likely reflects that BanRep tightened in the same months that oil and Ecopetrol rose.
   - The Fed rate is never significant.
5. **No multicollinearity problem.** Every VIF is between 1.11 and 1.52. The strongest pair is the BanRep rate and Colombian inflation (correlation 0.49), as expected from an inflation-targeting central bank.
6. **Sensitivity is not a premium, so the cost of equity stays CAPM.**
   - A Fama-MacBeth test across the 50 stocks prices the market (t = 2.8), but no macro factor earns a premium (every |t| < 1).
   - Adding the estimated macro premia anyway would lift Energy's cost of equity from 9.0% to 13.3% on pure noise.
   - The defensible cost of equity is the CAPM one (risk-free 5.29% + beta × 5%). The macro betas belong in scenario analysis, not in the discount rate.
7. **Scenario.** In a hawkish month (Fed +0.5 pp, BanRep +1 pp, inflation +0.5 pp in both countries, Brent −20%, market flat), the model predicts:
   - Energy -6.2%;
   - Consumer cyclical -3.0%;
   - Financials -1.4%;
   - under 0.5% for the rest.

![t statistics](outputs/charts/tstat_heatmap.png)

![Classic vs White](outputs/charts/classic_vs_white.png)

![Fama-MacBeth premia](outputs/charts/fama_macbeth_premia.png)

![Cost of equity](outputs/charts/cost_of_equity.png)

![Scenario](outputs/charts/macro_scenario.png)

![VIF](outputs/charts/vif.png)

![Energy plane](outputs/charts/energy_plane_3d.png)

## Data and method

- **Sectors.**
  - The US-listed companies of my 85-stock universe, grouped by Yahoo sector: Technology (10), Financials (17), Energy (7), Healthcare (4), Communication (5), Consumer cyclical (5) and Materials (2).
  - Returns are monthly, equal-weight and in USD, net of the 13-week T-bill rate.
  - Industrials and Consumer defensive have a single US-listed name each and are left out.
- **Factors.**
  - SPY excess return.
  - Month-on-month changes, in percentage points, of the Fed and BanRep policy rates and of year-on-year CPI inflation in the US and Colombia, all from the BIS.
  - Brent return, from month-end futures closes.
  - The US CPI for October 2025, missing in the BIS series, is linearly interpolated.
- **Regressions.**
  - OLS with classic and White (HC0) standard errors. Two-sided p-values use the t distribution with n − k − 1 = 113 degrees of freedom.
  - Tests:
    - the ANOVA F test;
    - the nested F test of CAPM vs the full model, and its White-robust Wald version;
    - White's heteroskedasticity test;
    - VIFs.
  - A plain-numpy implementation (`src/model.py`) is checked against statsmodels; `outputs/regressions.txt` has the full statsmodels output.
- **Priced premia.** Fama-MacBeth: full-sample betas of each of the 50 stocks on the six factors, then 120 monthly cross-sectional regressions of returns on those betas. The premia are the time-series means, with t = mean / (sd / √T).
- **Cost of equity.** 10-year Treasury yield in September 2026 plus beta × an assumed 5% equity premium (the same assumption as in my probabilistic DCF).

## Excel workbooks (Spanish, `excel/`)

- **`87_Esqueleto_Factores_Macro.xlsx`**, the worked model. Pick a sector from a drop-down and everything recalculates:
  - the data and the design matrix with residuals;
  - CAPM and the multifactor regression with LINEST, including classic and White standard errors, t, p and VIF;
  - the ANOVA table, the nested F test and the robust Wald test;
  - the White sandwich (X'X)⁻¹ X' diag(e²) X (X'X)⁻¹ step by step with MINVERSE and MMULT, and the VIFs as the diagonal of the inverse correlation matrix;
  - a scenario sheet, the cost of equity and six exam-style exercises.
  - For Energy it reproduces Python to eight decimals.
- **`87_Teoria_Regresion_Multiple.xlsx`**, the theory:
  - the concepts with a live example;
  - how to run and read Excel's Data Analysis regression tool, and what it cannot do (VIF, White);
  - exam traps, a phrase-to-formula translator and the Spanish function names.

## App

`outputs/macro_factor_explorer.html` refits the models in the browser. Choose the sector and the macro factors, switch between classic and White errors, and see the coefficients, p-values, VIFs, R² vs CAPM, the joint test and the actual-vs-fitted plot. Shock sliders show the predicted one-month excess return of every sector.

## Checks

- **`tests/test_macro.py` (pytest, 6 tests):**
  - OLS, classic and White errors, the nested and robust F tests, the VIFs and White's test match statsmodels;
  - Fama-MacBeth recovers a known premium on simulated data;
  - the recalculated Excel workbook matches Python;
  - the README's numbers match `metrics.json`.
- **`tests/parity_test.js` (Node and Playwright).** The JavaScript twin (`app/ols.js`) matches Python on 931 values (relative gap 1e-8). The page shows the same Energy p-values and scenario.

## Limitations

- **Same-month regressions.** These measure co-movement, not forecasting power or causality. Inflation is also published with a lag.
- **Small sectors.** Healthcare (4 names) and Materials (2) are thin and dominated by a few companies.
- **Weak premium tests.** Fifty stocks and 120 months are a weak test for factor premia; a larger cross-section could find what this one cannot.

## Development process and use of AI

I chose the question, the factors, the sectors from my universe and the tests to run, and decided what the workbooks should drill for the course's exams. I built the project with Claude (Anthropic) as a coding assistant. It helped write the data download, the regression toolkit, the browser twin, the workbooks, the charts and this README. I ran the data download on my own computer. Every number here is produced by the code and checked by the tests.

## Run

```bash
pip install -r requirements.txt
python src/fetch.py      # Yahoo Finance prices + BIS policy rates and CPI
python src/run.py        # outputs/metrics.json, regressions.txt and the app
python src/excel.py      # excel/*.xlsx
python src/charts.py
pytest -q
```

## Sources

- Price data: Yahoo Finance, through the `yfinance` package.
- Bank for International Settlements: central bank policy rates (WS_CBPOL) and consumer prices (WS_LONG_CPI), stats.bis.org.
- White, H. (1980). A heteroskedasticity-consistent covariance matrix estimator and a direct test for heteroskedasticity. *Econometrica*, 48(4), 817-838.
- Fama, E. F., and MacBeth, J. D. (1973). Risk, return, and equilibrium: empirical tests. *Journal of Political Economy*, 81(3), 607-636.
- Chen, N.-F., Roll, R., and Ross, S. A. (1986). Economic forces and the stock market. *Journal of Business*, 59(3), 383-403.
