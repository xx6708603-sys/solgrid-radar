"use strict";
const DATA = window.SOLGRID_DATA;
const COLORS = ["#51cf66", "#4dabf7", "#ffd43b", "#ff8787"];
let current = Object.keys(DATA.tokens)[0];

document.getElementById("mode").textContent =
  "Data mode: " + DATA.mode + " · Capital $" + DATA.capital_usd.toLocaleString();

const tokenBar = document.getElementById("tokens");
Object.keys(DATA.tokens).forEach(sym => {
  const b = document.createElement("button");
  b.textContent = sym;
  b.onclick = () => { current = sym; render(); };
  b.dataset.sym = sym;
  tokenBar.appendChild(b);
});

function fmtPct(v) {
  const cls = v >= 0 ? "pos" : "neg";
  return `<span class="${cls}">${v >= 0 ? "+" : ""}${v.toFixed(2)}%</span>`;
}

function drawEquity(strategies) {
  const cv = document.getElementById("equity");
  const ctx = cv.getContext("2d");
  const W = cv.width, H = cv.height, pad = 44;
  ctx.clearRect(0, 0, W, H);
  let min = Infinity, max = -Infinity;
  strategies.forEach(s => s.equity_curve.forEach(p => {
    min = Math.min(min, p[1]); max = Math.max(max, p[1]);
  }));
  const span = (max - min) || 1;
  min -= span * 0.05; max += span * 0.05;
  ctx.strokeStyle = "#33406e"; ctx.fillStyle = "#9aa3b8"; ctx.font = "11px sans-serif";
  for (let i = 0; i <= 4; i++) {
    const y = pad + (H - 2 * pad) * i / 4;
    const v = max - (max - min) * i / 4;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - 8, y); ctx.stroke();
    ctx.fillText("$" + Math.round(v).toLocaleString(), 2, y + 3);
  }
  // circuit-breaker line at 80% of capital
  const by = pad + (H - 2 * pad) * (max - DATA.capital_usd * 0.8) / (max - min);
  if (by > pad && by < H - pad) {
    ctx.strokeStyle = "#ff6b6b"; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(pad, by); ctx.lineTo(W - 8, by); ctx.stroke();
    ctx.setLineDash([]); ctx.fillStyle = "#ff6b6b";
    ctx.fillText("breaker −20%", W - 110, by - 4);
  }
  strategies.forEach((s, si) => {
    ctx.strokeStyle = COLORS[si % COLORS.length]; ctx.lineWidth = 1.6;
    ctx.beginPath();
    s.equity_curve.forEach((p, i) => {
      const x = pad + (W - pad - 8) * i / (s.equity_curve.length - 1);
      const y = pad + (H - 2 * pad) * (max - p[1]) / (max - min);
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    });
    ctx.stroke();
  });
  document.getElementById("legend").innerHTML = strategies.map((s, i) =>
    `<span><span class="sw" style="background:${COLORS[i % COLORS.length]}"></span>${s.strategy}</span>`).join("");
}

function drawPrice(series) {
  const cv = document.getElementById("price");
  const ctx = cv.getContext("2d");
  const W = cv.width, H = cv.height, pad = 44;
  ctx.clearRect(0, 0, W, H);
  if (!series || series.length < 2) return;
  let min = Infinity, max = -Infinity;
  series.forEach(p => { min = Math.min(min, p[1]); max = Math.max(max, p[1]); });
  const span = (max - min) || 1;
  min -= span * 0.05; max += span * 0.05;
  ctx.strokeStyle = "#33406e"; ctx.fillStyle = "#9aa3b8"; ctx.font = "11px sans-serif";
  for (let i = 0; i <= 2; i++) {
    const y = pad / 2 + (H - pad) * i / 2;
    const v = max - (max - min) * i / 2;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - 8, y); ctx.stroke();
    ctx.fillText("$" + (v >= 1 ? v.toFixed(2) : v.toPrecision(2)), 2, y + 3);
  }
  const change = (series[series.length - 1][1] / series[0][1] - 1) * 100;
  ctx.strokeStyle = change >= 0 ? "#51cf66" : "#ff8787"; ctx.lineWidth = 1.6;
  ctx.beginPath();
  series.forEach((p, i) => {
    const x = pad + (W - pad - 8) * i / (series.length - 1);
    const y = pad / 2 + (H - pad) * (max - p[1]) / (max - min);
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();
  const fmt = v => "$" + (v >= 1 ? v.toFixed(2) : v.toPrecision(3));
  document.getElementById("pricestats").innerHTML =
    `start ${fmt(series[0][1])} · end ${fmt(series[series.length - 1][1])} · ` +
    `window ${fmtPct(change)} · low ${fmt(Math.min(...series.map(p => p[1])))} · ` +
    `high ${fmt(Math.max(...series.map(p => p[1])))}`;
}

function render() {
  document.querySelectorAll("#tokens button").forEach(b =>
    b.classList.toggle("active", b.dataset.sym === current));
  const t = DATA.tokens[current];
  drawEquity(t.strategies);
  drawPrice(t.price_series);
  document.querySelector("#stats tbody").innerHTML = t.strategies.map(s => `<tr>
    <td>${s.strategy}</td><td>${fmtPct(s.total_return_pct)}</td>
    <td>${fmtPct(s.max_drawdown_pct)}</td><td>${s.trades}</td>
    <td>$${s.realized_grid_profit.toLocaleString()}</td>
    <td>$${s.fees_paid.toLocaleString()}</td><td>${s.breaker_events}</td>
    <td>$${s.final_equity.toLocaleString()}</td></tr>`).join("");
  const r = t.risk;
  document.getElementById("riskscore").textContent = `${r.score} / 100 · grade ${r.grade}`;
  document.getElementById("riskfill").style.width = r.score + "%";
  document.getElementById("riskmeta").textContent =
    `mint ${t.mint.slice(0, 6)}…${t.mint.slice(-4)} · pool ${t.pool_address.slice(0, 18)}…`;
  const labels = { volatility: "Volatility", liquidity: "Pool liquidity",
    market_cap: "Market cap", drawdown: "Window drawdown",
    holder_concentration: "Top-10 holders" };
  document.getElementById("factors").innerHTML = Object.entries(r.factors).map(([k, f]) => `
    <div class="factor"><div>${labels[k]} (w${f.weight})</div>
    <div class="bar"><div class="fill" style="width:${Math.round(f.subscore * 100)}%"></div></div>
    <div>${Math.round(f.subscore * 100)}%</div></div>`).join("");
  document.getElementById("notes").innerHTML =
    r.notes.map(n => `<div class="note">⚠ ${n}</div>`).join("");
}
render();
