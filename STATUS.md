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

## W2 — Model depth ✅ complete & verified

- **Fleet-pooled fit** (`app/soh/pooled.py`) — pools observations across assets of
  a chemistry and regresses `1-SoH = b_cyc·stress·√EFC + b_cal·stress·√days` with
  per-asset stress factors from telematics. Differing duty cycles break the
  single-asset collinearity, making `b_cyc`/`b_cal` separately identifiable. The
  per-asset capacity-loss split shown in the API is now **data-derived** from these
  coefficients (not the ground-truth physics).
- **Coefficient-recovery eval** (`app/eval/harness.py`) — validates the pooled fit
  against the generating coefficients: **max 2.7%, mean 1.4% relative error**
  (NMC b_cyc 0.3% / b_cal 1.6%; LFP b_cyc 0.9% / b_cal 2.7%).
- **Predictive-maintenance scheduler** (`app/ops/schedule.py`) — RUL-driven,
  downtime-aware work-order queue: parallel service bays + parts lead time,
  worst-first sequencing, `overdue` flag when a swap can't complete before the EoL
  knee. Tunable via `?bays=&parts_lead_days=`. Current fleet: 6 scheduled, 5
  overdue, queue clears day 48 (1 bay / 30-day lead) → day 30 (2 bays / 21-day lead).
- **Maintenance agent** (`app/agents/maintenance.py`) — Claude ops narrative over
  the queue with deterministic fallback.
- **New endpoints** — `/api/maintenance`, `/api/model`; eval now includes
  `coefficient_recovery`. New script `scripts/run_maintenance.py`.
- **Real-data seam** — data layer isolated behind `fleet.py`'s `observed_series` /
  `current_state` contract; NASA / Severson adapters are a drop-in (documented, not
  yet wired — synthetic data is already physically grounded).

## Next

- **W3** — Next.js fleet war-room dashboard (design in Stitch, mirror CellSentry):
  health board + per-asset SoH/RUL trajectory chart + maintenance queue + brief panel.
- **W4** — expand eval (early-warning lead time, per-chemistry breakdown),
  architecture diagram, pitch deck, demo video. Optionally wire a real cycling
  dataset through the data adapter.
