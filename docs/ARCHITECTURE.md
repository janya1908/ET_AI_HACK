# FleetMind — Architecture

![FleetMind architecture](architecture.svg)

FleetMind is the **fleet-operator** module of the platform: it turns battery
telemetry into per-asset State-of-Health (SoH), remaining-useful-life (RUL), and
a prioritised predictive-maintenance plan. The whole backend runs with **zero
external dependencies** (no database, no API key required) and degrades
gracefully to deterministic behaviour when no LLM key is set.

## Data flow

```
Data  ──▶  Degradation engine  ──▶  Agents  ──▶  API  ──▶  Dashboard
                  │
                  └──▶  Eval & Validation  (synthetic + real NASA data)
```

### 1. Data layer — `app/data/`
A single observation contract (`observed_series` → `{efc, day, soh_observed}`)
backs both data sources, so the exact same model code runs on either:

| Source | What | File |
| --- | --- | --- |
| Synthetic-but-physical fleet | 10 EV assets (e-bus/van/rickshaw, NMC & LFP), weekly BMS capacity + realistic noise, CRC32-seeded for reproducibility | `fleet.py` |
| NASA battery aging dataset | Real cells B0005/06/07/18, per-cycle discharge capacity | `nasa.py` + `nasa_capacity.csv` |

### 2. Degradation engine — `app/soh/`
The intellectual core. All NumPy, all deterministic.

- **Estimator** (`estimator.py`) — fits a 2-mechanism fade curve by least
  squares: `1 − SoH = a·√EFC + c·EFC` (SEI √-fade + linear late-life wear-out).
  The two bases are not collinear, so both are identifiable per asset.
- **Fleet-pooled fit** (`pooled.py`) — within one constant-duty asset, cycle and
  calendar ageing are collinear. Pooling assets with *different* duty cycles
  breaks the degeneracy and recovers the physical `b_cyc` / `b_cal` coefficients
  (validated to <2.7% of ground truth), giving a data-derived cycle-vs-calendar
  split of each asset's capacity loss.
- **RUL projection** (`rul.py`) — bisection of the fitted curve to the 80%
  end-of-life knee → days (or cycles) remaining + health band.
- **Physics prior** (`degradation.py`) — semi-empirical model (Arrhenius
  temperature, depth-of-discharge and C-rate stress; per-chemistry NMC/LFP
  coefficients) that both generates the synthetic fleet and informs attribution.

### 3. Agent layer — `app/agents/`
Claude (`claude-opus-4-8`, `claude-haiku-4-5` for bulk) with a deterministic
template fallback so the API is always useful:

- **Asset-health briefing agent** — executive health brief + physics-derived
  maintenance recommendations.
- **Predictive-maintenance scheduler** (`app/ops/schedule.py` + agent) — a
  downtime-aware work-order queue (parallel bays, parts lead time), flagging
  assets that can't be serviced before failure, plus an ops-plan narrative.

### 4. API — `app/api/routes.py` (FastAPI)
`/health · /fleet · /asset/{id} · /maintenance · /model · /eval · /validation ·
/validation/cells`

### 5. Dashboard — `frontend/` (Next.js + recharts)
Three-pane war-room (fleet board · asset detail with SoH/RUL trajectory chart ·
brief + maintenance queue), plus a Validation view that charts the real NASA
cells and the model's accuracy on them.

## Eval & Validation — `app/eval/`
- **Synthetic harness** (`harness.py`) — temporal-holdout SoH MAE 0.08 pp, RUL
  MAPE 2.5%, pooled coefficient recovery max 2.7%.
- **Real-data validation** (`nasa_eval.py`) — model adequacy (full-trajectory
  in-sample RMSE ≤ 2.0% SoH) + knee-onset forecast (SoH MAE 3.4 pp, RUL median
  ~21 cycles) on the NASA cells.

## Scalability notes
- The data contract makes new fleets or real datasets drop-in adapters.
- The estimator/pooled fit are closed-form least squares — O(n) per asset,
  trivially parallel across a fleet of thousands.
- Stateless FastAPI + a static Next.js front end scale horizontally; the graph of
  models is per-asset and embarrassingly parallel.
