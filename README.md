# FleetMind — EV Battery Asset Performance & RUL Intelligence

**ET AI Hackathon 2026 · Problem Statement 3 (Industrial EV Supply Chain & Asset Intelligence).**
FleetMind is the **fleet-operator** module of the platform: it turns raw battery
telemetry into per-asset **State-of-Health (SoH)**, **remaining-useful-life (RUL)**
predictions, and prioritised **predictive-maintenance** actions for an EV fleet.
(Sibling module: **CellSentry**, the upstream supply-chain risk & traceability engine.)

## What it does

- **Battery health board** — every asset ranked worst-first by current SoH, with
  its health band (`healthy` / `aging` / `end_of_life`), projected RUL, and the
  dominant physical fade driver (heat, fast-charging, deep discharge, throughput).
- **Degradation engine** — a semi-empirical Li-ion model (sqrt-of-throughput SEI
  ageing + calendar ageing, accelerated by Arrhenius temperature, depth-of-discharge
  and C-rate stress factors) grounded in published aging literature. Per-asset
  coefficients are fit to observed BMS capacity readings by least squares.
- **Fleet-pooled fit** — a single asset can't separate cycle from calendar ageing
  (they're collinear at constant duty). Pooling assets with *different* duty cycles
  breaks the degeneracy and **recovers the physical coefficients to within ~3% of
  ground truth**, enabling a data-derived cycle-vs-calendar split of every asset's
  capacity loss.
- **RUL projection** — extrapolates the fitted curve forward to the 80%
  end-of-life knee, giving days-to-replacement per asset.
- **Predictive-maintenance scheduler** — turns RUL projections into a prioritised,
  downtime-aware service queue (parallel bays, parts lead time), flagging assets
  that can't be serviced before failure and quantifying the lead time that early
  prediction removes from the critical path.
- **Agents** — Claude writes an executive asset-health brief and a maintenance ops
  plan; the engine derives physics-based recommendations (deterministic fallback so
  the whole API runs with **zero external dependencies / no API key**).
- **Evaluation harness** — honest temporal-holdout accuracy against ground-truth
  degradation trajectories (see numbers below).

## Headline metrics (`python scripts/run_eval.py`, reproducible)

| Metric | Value |
| --- | --- |
| SoH prediction MAE (temporal holdout, 60% cutoff) | **0.089 percentage points** |
| SoH prediction RMSE | ~0.10 pp |
| RUL median absolute error (time-to-80%-knee) | **~17 days** |
| RUL median absolute percentage error | **~2.5%** |
| Pooled cycle/calendar coefficient recovery error | **max 2.7%, mean 1.4%** |

The in-sample fit RMSE (~0.6%) equals the simulated BMS measurement-noise floor —
i.e. the model explains all of the signal and none of the noise.

## Architecture

```
backend/  FastAPI
  app/
    soh/        degradation model · estimator · pooled fleet fit · RUL projection · service layer
    data/       synthetic-but-physical EV fleet (deterministic, CRC32-seeded noise)
    ops/        predictive-maintenance scheduler (downtime-aware work-order queue)
    agents/     Claude asset-health + maintenance agents (+ deterministic fallback)
    eval/       temporal-holdout harness (SoH · RUL · coefficient recovery)
    api/        /health · /fleet · /asset/{id} · /maintenance · /model · /eval
  scripts/      demo.py · run_eval.py · run_maintenance.py
frontend/  Next.js dashboard (W3)
```

The fleet data is **synthetic but physical**: trajectories come from the same
degradation model, parameterised to match real NMC/LFP fade rates. The data layer
is isolated behind `app/data/fleet.py`'s `observed_series` / `current_state`
contract, so swapping in real cycling datasets (NASA battery aging, MIT–Stanford
"Severson") is a drop-in adapter.

## Run it

```bash
cd backend
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt

# headless proofs
./.venv/bin/python scripts/demo.py        # fleet health board + worst-asset drill-down
./.venv/bin/python scripts/run_eval.py    # degradation-prediction accuracy

# API
./.venv/bin/uvicorn app.main:app --reload --port 8000
#   GET /api/fleet            fleet health board
#   GET /api/asset/{id}       per-asset history + projection + recommendations
#   GET /api/asset/{id}?brief=true   include the LLM health brief
#   GET /api/maintenance      predictive-maintenance work-order queue (?bays=&parts_lead_days=&plan=)
#   GET /api/model            fleet-pooled cycle/calendar coefficients
#   GET /api/eval             accuracy metrics (SoH · RUL · coefficient recovery)
```

Set `ANTHROPIC_API_KEY` in `backend/.env` to enable live Claude health briefs
(`claude-opus-4-8` by default; set `BRIEFING_MODEL=claude-haiku-4-5` to cut cost).

## Status

W1 vertical slice + W2 model depth complete & verified — see [STATUS.md](STATUS.md).
