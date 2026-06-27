# FleetMind — Build Status

## W1 — Vertical slice (battery SoH / RUL core) ✅ complete & verified

**Goal:** end-to-end slice proving the intellectual core — predict per-asset
battery State-of-Health and remaining-useful-life from observed telemetry, with
honest accuracy numbers.

Built & verified (backend, headless + TestClient):

- **Degradation model** (`app/soh/degradation.py`) — semi-empirical Li-ion fade:
  `loss = b_cyc·stress·√EFC + b_cal·stress·√days`, with Arrhenius temperature,
  DoD and C-rate stress factors; per-chemistry coefficients (NMC ~1.5k EFC, LFP
  ~3.5k EFC to the 80% knee).
- **Synthetic-but-physical fleet** (`app/data/fleet.py`) — 10 diverse assets
  (e-bus / e-van / e-rickshaw, NMC & LFP, hot/temperate, light/heavy duty),
  weekly capacity samples + realistic BMS noise. **CRC32-seeded → byte-identical
  across runs** (eval numbers reproducible).
- **Estimator** (`app/soh/estimator.py`) — one-parameter least-squares fit of the
  fade curve to observed BMS data. (Cycle vs calendar are collinear within a
  single constant-duty asset; separating them is a W2 fleet-pooled-fit task.)
- **RUL projection** (`app/soh/rul.py`) — bisection to the 80% knee → days/EFC
  remaining + health band; forward projection series for charting.
- **Asset-health agent** (`app/agents/health_brief.py`) — Claude exec brief +
  physics-derived maintenance recs, deterministic fallback when no API key.
- **Eval harness** (`app/eval/harness.py`) — temporal holdout vs ground truth.
- **API** (`app/api/routes.py`) — `/health`, `/fleet`, `/asset/{id}`, `/eval`.

**Verified results (reproducible):**

| Metric | Value |
| --- | --- |
| SoH MAE (holdout) | 0.089 pp |
| SoH RMSE | ~0.10 pp |
| RUL median abs error | ~17 days |
| RUL MAPE | ~2.5% |
| Fleet | 10 assets · avg SoH 75.1% · 9 at-risk · 5 end-of-life |

All endpoints pass via FastAPI `TestClient`; `demo.py` and `run_eval.py` run
headless with no API key.

## Next

- **W2** — fleet-pooled fit to separate cycle vs calendar coefficients; richer
  duty-cycle telematics; predictive-maintenance scheduling agent; optional swap-in
  of real NASA / Severson cycling data.
- **W3** — Next.js fleet war-room dashboard (design in Stitch, mirror CellSentry):
  health board + per-asset SoH/RUL trajectory chart + brief panel.
- **W4** — expand eval (early-warning lead time, per-chemistry breakdown),
  architecture diagram, pitch deck, demo video.
