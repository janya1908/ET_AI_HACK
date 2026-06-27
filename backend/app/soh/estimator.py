"""SoH estimator — fits the degradation prior to observed BMS data.

The physical model says capacity loss is the sum of a cycle (sqrt-EFC) term and
a calendar (sqrt-days) term. But within a *single* asset run at constant duty,
throughput and time are proportional (EFC = rate * days), so sqrt(EFC) and
sqrt(days) are perfectly collinear and the two coefficients are not separately
identifiable. What *is* identifiable — and all we need for SoH/RUL prediction —
is the combined fade rate, which we anchor to the natural battery-ageing clock:

    1 - SoH  =  a * sqrt(EFC)

so fitting the per-asset coefficient `a` is a one-parameter linear least-squares
problem over the observed (noisy) capacity series. Constraining a >= 0 keeps the
fit physical (capacity does not spontaneously recover).

Separating the cycle vs calendar *contributions* requires either a fleet-level
pooled fit across assets with differing duty cycles, or rest-period data — that
is a Week-2 enhancement. The per-asset cycle/calendar split surfaced elsewhere
comes from the physical model's stress factors, not from this regression.

The estimator only ever sees `soh_observed`; the ground-truth `soh_true` /
spec coefficients are never used here. That separation is what makes the eval
in eval/harness.py an honest measure of prediction accuracy.
"""
from __future__ import annotations

import math

import numpy as np


class DegradationFit:
    """Fitted per-asset degradation curve: loss = a * sqrt(EFC)."""

    def __init__(self, a: float, n: int, rmse: float) -> None:
        self.a = a          # combined fade coefficient per root equivalent-full-cycle
        self.n = n          # number of points fitted
        self.rmse = rmse    # in-sample fit RMSE (SoH fraction)

    def soh_at(self, efc: float, days: float = 0.0) -> float:
        loss = self.a * math.sqrt(max(efc, 0.0))
        return max(0.0, min(1.0, 1.0 - loss))


def fit(series: list[dict]) -> DegradationFit:
    """Fit `a` to a list of {efc, soh_observed} points by least squares."""
    efc = np.array([p["efc"] for p in series], dtype=float)
    loss = 1.0 - np.array([p["soh_observed"] for p in series], dtype=float)

    x = np.sqrt(np.maximum(efc, 0.0))
    denom = float(np.dot(x, x))
    a = float(np.dot(x, loss) / denom) if denom > 0 else 0.0
    a = max(0.0, a)  # capacity loss is non-negative

    pred_loss = a * x
    rmse = float(np.sqrt(np.mean((pred_loss - loss) ** 2))) if len(loss) else 0.0
    return DegradationFit(a=a, n=len(series), rmse=rmse)
