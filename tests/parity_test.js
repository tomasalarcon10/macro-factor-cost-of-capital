// app/ols.js against src/model.py (outputs/parity.json), then the built page in Chromium.
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
const O = require(path.join(root, "app/ols.js"));
const P = JSON.parse(fs.readFileSync(path.join(root, "outputs/parity.json"), "utf8"));
const A = JSON.parse(fs.readFileSync(path.join(root, "outputs/app_data.json"), "utf8"));
const rel = (a, b) => Math.abs(a - b) / Math.max(Math.abs(b), 1e-9);
let gap = 0, nchk = 0;
for (const s of A.sectors) {
  for (const q of P.fits[s]) {
    const r = O.ols(A.Y[s], q.cols.map(c => A.X[c]));
    for (const k of ["b", "se", "se_w", "t", "t_w", "p", "p_w"]) q[k].forEach((v, i) => { gap = Math.max(gap, v < 1e-9 ? Math.abs(r[k][i] - v) : rel(r[k][i], v)); nchk++; });
    for (const k of ["r2", "adj_r2", "F", "sse"]) { gap = Math.max(gap, rel(r[k], q[k])); nchk++; }
  }
  const X = A.factors.map(f => A.X[f]), fit = O.ols(A.Y[s], X), e = P.extra[s];
  const pf = O.partialF(A.Y[s], [A.X.MKT], X), w = O.waldRobust(fit, [2, 3, 4, 5, 6]);
  const sc = A.factors.reduce((a, f, j) => a + fit.b[j + 1] * A.scenario[f], 0);
  [[pf.F, e.partial_F], [pf.p, e.partial_F_p], [w.F, e.robust_F], [w.p, e.robust_F_p], [sc, e.scenario]].forEach(([a, b]) => { gap = Math.max(gap, rel(a, b)); nchk++; });
}
O.vif(A.factors.map(f => A.X[f])).forEach((v, i) => gap = Math.max(gap, rel(v, P.vif[i])));
console.log(`ols parity: ${nchk} values, max relative gap ${gap.toExponential(1)}`);
if (gap > 1e-6) process.exit(1);
(async () => {
  const { chromium } = require("playwright");
  const br = await chromium.launch(process.env.BP ? { executablePath: process.env.BP } : {});
  const p = await br.newPage({ viewport: { width: 1450, height: 1050 } });
  const errs = []; p.on("pageerror", e => errs.push(String(e)));
  if (process.env.PLOTLY_JS) await p.route(/cdnjs/, r => r.fulfill({ path: process.env.PLOTLY_JS, contentType: "text/javascript" }));
  await p.goto("file://" + path.join(root, "outputs/macro_factor_explorer.html"));
  await p.waitForTimeout(3000);
  const st = await p.evaluate(() => window.__state);
  const exp = P.fits["Energy"][3];
  const pg = Math.max(...st.p.map((v, i) => Math.abs(v - exp.p_w[i])));
  const sg = Math.abs(st.scen[2] - P.extra["Energy"].scenario);
  if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT, fullPage: true });
  console.log(`browser (Energy, all factors, White): R2 ${st.r2.toFixed(4)} vs ${exp.r2.toFixed(4)}; max p gap ${pg.toExponential(1)}; scenario gap ${sg.toExponential(1)}; ${errs.length} page errors`);
  await br.close();
  if (errs.length || pg > 1e-6 || sg > 1e-9) process.exit(1);
})();
