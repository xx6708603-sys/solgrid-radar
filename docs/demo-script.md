# SolGrid Radar — Demo Video Script (≤3 minutes, English narration)

Numbers in [brackets] are placeholders: replace with live-run values before recording.
Record after the Dec 11 live run; keep the fixture-vs-live label honest on screen.

## 0:00–0:20 Hook
Narration: "Same token, same 90 days. Buy and hold lost [85.75] percent.
A disciplined grid lost [7.73]. The difference is not prediction — it is
position discipline. This is SolGrid Radar, a paper-trading lab for Solana
tokens, built on CoinGecko data."
Screen: dashboard, BONK selected, two equity curves diverging.

## 0:20–0:50 Risk radar first
Narration: "Before any backtest, the risk radar scores the token from 0 to
100. [BONK] scores [58] — high volatility, thin pool liquidity, concentrated
holders. Five factors, each explainable, each traced to CoinGecko market and
onchain data plus Solana RPC holder counts."
Screen: risk panel, factor bars lighting up one by one.

## 0:50–1:30 Two grids, one lesson
Narration: "Two grids run the same history: a wide ±40 percent band and an
active ±20. The wide grid draws down less and pays less in fees; the active
grid trades more and bleeds fees in a downtrend. Daily DCA and buy-and-hold
run alongside, so the grid has to earn its complexity."
Screen: strategy table + curves; highlight fees column.

## 1:30–2:10 Circuit breaker moment
Narration: "At minus 20 percent equity, the breaker trips: buys pause, sells
continue. It only resumes at 85 percent, so it cannot flap on and off. In
this crash the breaker fired [3] times — each one a decision not to average
into a collapse."
Screen: zoom into equity curve crossing the breaker line; breaker log entries.

## 2:10–2:40 Data you can verify
Narration: "Prices and pool liquidity come from CoinGecko — market chart,
markets snapshot, and onchain pool OHLCV. Holder concentration comes from
read-only Solana RPC. No wallet, no signing, no orders. The fill model is
deliberately simple — touch a level, fill the lot — and the README says so."
Screen: code path (coingecko_client.py, solana_rpc.py), .env.example with no key.

## 2:40–3:00 Close
Narration: "SolGrid Radar does not promise profit. It answers one question
honestly: does this token deserve a grid, and what would the discipline have
cost? Clone the repo, run one command, and check the numbers yourself."
Screen: repo URL, run command, dashboard final frame.

## Recording checklist
- [ ] Live data run completed; all [bracket] numbers replaced
- [ ] "Data: CoinGecko" attribution visible on dashboard shots
- [ ] No API key, wallet, or account identifiers on screen
- [ ] Runtime ≤ 3:00; captions burned in
