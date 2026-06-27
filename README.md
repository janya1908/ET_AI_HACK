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
- **RUL projection** — extrapolates the fitted curve forward to the 80%
  end-of-life knee, giving days-to-replacement per asset.
- **Asset-health agent** — Claude writes an executive health brief and the engine
  derives physics-based maintenance recommendations (deterministic fallback so the
  whole API runs with **zero external dependencies / no API key**).
- **Evaluation harness** — honest temporal-holdout accuracy against ground-truth
  degradation trajectories (see numbers below).

## Headline metrics (`python scripts/run_eval.py`, reproducible)

| Metric | Value |
| --- | --- |
| SoH prediction MAE (temporal holdout, 60% cutoff) | **0.089 percentage points** |
| SoH prediction RMSE | ~0.10 pp |
| RUL median absolute error (time-to-80%-knee) | **~17 days** |
| RUL median absolute percentage error | **~2.5%** |

The in-sample fit RMSE (~0.6%) equals the simulated BMS measurement-noise floor —
i.e. the model explains all of the signal and none of the noise.

## Architecture

```
backend/  FastAPI
  app/
    soh/        degradation model · estimator (least-squares fit) · RUL projection · service layer
    data/       synthetic-but-physical EV fleet (deterministic, CRC32-seeded noise)
    agents/     Claude asset-health briefing agent (+ deterministic fallback)
    eval/       temporal-holdout degradation-prediction harness
    api/        /health · /fleet · /asset/{id} · /eval
  scripts/      demo.py · run_eval.py
frontend/  Next.js dashboard (W3)
```

The fleet data is **synthetic but physical**: trajectories come from the same
degradation model, parameterised to match real NMC/LFP fade rates. Swapping in
real cycling datasets (NASA battery aging, MIT–Stanford "Severson") is a drop-in
replacement for `app/data/fleet.py`.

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
#   GET /api/eval             accuracy metrics
```

Set `ANTHROPIC_API_KEY` in `backend/.env` to enable live Claude health briefs
(`claude-opus-4-8` by default; set `BRIEFING_MODEL=claude-haiku-4-5` to cut cost).

## Status

W1 vertical slice complete & verified — see [STATUS.md](STATUS.md).
