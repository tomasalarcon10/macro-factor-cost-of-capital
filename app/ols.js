// Twin of src/model.py: OLS with classic and White (HC0) errors, VIF, nested F, robust Wald.
const OLS = (() => {
  function lgamma(x) {
    const cf = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x -= 1; let s = cf[0]; for (let i = 1; i < 9; i++) s += cf[i] / (x + i); const t = x + 7.5; return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(s);
  }
  function betacf(a, b, x) {
    const T = 1e-300, qab = a + b, qap = a + 1, qam = a - 1; let c = 1, d = 1 - qab * x / qap; d = 1 / (Math.abs(d) < T ? T : d); let h = d;
    for (let m = 1; m < 500; m++) {
      const m2 = 2 * m; let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
      d = 1 + aa * d; if (Math.abs(d) < T) d = T; c = 1 + aa / c; if (Math.abs(c) < T) c = T; d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
      d = 1 + aa * d; if (Math.abs(d) < T) d = T; c = 1 + aa / c; if (Math.abs(c) < T) c = T; d = 1 / d; const de = d * c; h *= de; if (Math.abs(de - 1) < 1e-16) break;
    }
    return h;
  }
  function ibeta(a, b, x) { if (x <= 0) return 0; if (x >= 1) return 1; const bt = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x)); return x < (a + 1) / (a + b + 2) ? bt * betacf(a, b, x) / a : 1 - bt * betacf(b, a, 1 - x) / b; }
  const tCdf = (t, df) => { const tail = 0.5 * ibeta(df / 2, 0.5, df / (df + t * t)); return t < 0 ? tail : 1 - tail; };
  const tSf2 = (t, df) => ibeta(df / 2, 0.5, df / (df + t * t));
  const fSf = (F, d1, d2) => F <= 0 ? 1 : ibeta(d2 / 2, d1 / 2, d2 / (d2 + d1 * F));
  function inv(A) {
    const n = A.length, M = A.map((r, i) => [...r, ...r.map((_, j) => (i === j ? 1 : 0))]);
    for (let c = 0; c < n; c++) {
      let piv = c;
      for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[piv][c])) piv = r;
      [M[c], M[piv]] = [M[piv], M[c]];
      const d = M[c][c];
      for (let j = 0; j < 2 * n; j++) M[c][j] /= d;
      for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c]; if (f) for (let j = 0; j < 2 * n; j++) M[r][j] -= f * M[c][j]; }
    }
    return M.map(r => r.slice(n));
  }
  function ols(y, cols) {
    const n = y.length, k = cols.length + 1, X = y.map((_, i) => [1, ...cols.map(c => c[i])]);
    const XtX = Array.from({ length: k }, (_, a) => Array.from({ length: k }, (_, b) => { let s = 0; for (let i = 0; i < n; i++) s += X[i][a] * X[i][b]; return s; }));
    const Xty = Array.from({ length: k }, (_, a) => { let s = 0; for (let i = 0; i < n; i++) s += X[i][a] * y[i]; return s; });
    const Q = inv(XtX), b = Q.map(r => r.reduce((s, v, j) => s + v * Xty[j], 0));
    const e = y.map((v, i) => v - X[i].reduce((s, x, j) => s + x * b[j], 0));
    const ybar = y.reduce((a, v) => a + v, 0) / n;
    const sse = e.reduce((a, v) => a + v * v, 0), sst = y.reduce((a, v) => a + (v - ybar) ** 2, 0), ssr = sst - sse, s2 = sse / (n - k);
    const meat = Array.from({ length: k }, (_, a) => Array.from({ length: k }, (_, c) => { let s = 0; for (let i = 0; i < n; i++) s += X[i][a] * X[i][c] * e[i] * e[i]; return s; }));
    const mm = (A, B) => A.map(r => B[0].map((_, j) => r.reduce((s, v, l) => s + v * B[l][j], 0)));
    const Vw = mm(mm(Q, meat), Q);
    const se = Q.map((r, i) => Math.sqrt(r[i] * s2)), se_w = Vw.map((r, i) => Math.sqrt(r[i]));
    const t = b.map((v, i) => v / se[i]), t_w = b.map((v, i) => v / se_w[i]);
    const F = (ssr / (k - 1)) / s2;
    return { b, se, se_w, t, t_w, p: t.map(v => tSf2(v, n - k)), p_w: t_w.map(v => tSf2(v, n - k)), r2: ssr / sst, adj_r2: 1 - (sse / (n - k)) / (sst / (n - 1)),
      F, F_p: fSf(F, k - 1, n - k), sse, ssr, sst, n, k, Vw };
  }
  function partialF(y, small, big) {
    const a = ols(y, small), c = ols(y, big), q = c.k - a.k, F = ((a.sse - c.sse) / q) / (c.sse / (c.n - c.k));
    return { F, p: fSf(F, q, c.n - c.k), q };
  }
  function waldRobust(fit, idx) {
    const bb = idx.map(i => fit.b[i]), V = inv(idx.map(i => idx.map(j => fit.Vw[i][j])));
    const W = bb.reduce((s, v, i) => s + v * V[i].reduce((a, x, j) => a + x * bb[j], 0), 0), q = idx.length;
    return { F: W / q, p: fSf(W / q, q, fit.n - fit.k) };
  }
  function vif(cols) { return cols.map((c, j) => 1 / (1 - ols(c, cols.filter((_, i) => i !== j)).r2)); }
  return { ols, partialF, waldRobust, vif, tSf2, fSf, inv };
})();
if (typeof module !== "undefined") module.exports = OLS;
