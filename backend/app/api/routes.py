"""API routes."""
from fastapi import APIRouter, HTTPException

from ..agents.maintenance import generate_plan
from ..config import get_settings
from ..data import nasa
from ..eval.harness import run_all
from ..eval.nasa_eval import evaluate as nasa_evaluate
from ..models.schema import AssetDetail, AssetSummary, FleetResponse
from ..ops.schedule import build_schedule
from ..soh import pooled, service

router = APIRouter()


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "llm_enabled": bool(settings.anthropic_api_key),
        "eol_soh": settings.eol_soh,
    }


@router.get("/fleet", response_model=FleetResponse)
def get_fleet() -> FleetResponse:
    """Fleet health board: every asset's current SoH, RUL and dominant driver,
    worst-first."""
    data = service.build_fleet()
    return FleetResponse(
        assets=[AssetSummary(**a) for a in data["assets"]],
        meta=data["meta"],
    )


@router.get("/asset/{asset_id}", response_model=AssetDetail)
def get_asset(asset_id: str, brief: bool = False) -> AssetDetail:
    """Full per-asset detail: observed history, fitted curve, RUL projection,
    recommendations and (optionally) an LLM-written health brief."""
    detail = service.build_detail(asset_id, generate_llm_brief=brief)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"unknown asset '{asset_id}'")
    return AssetDetail(**detail)


@router.get("/maintenance")
def maintenance(
    bays: int = 1, parts_lead_days: int = 30, plan: bool = False
) -> dict:
    """Predictive-maintenance service queue: RUL-driven, downtime-aware work
    orders worst-first. Pass plan=true for an LLM-written ops narrative."""
    schedule = build_schedule(max_concurrent=bays, parts_lead_days=parts_lead_days)
    schedule["plan"] = generate_plan(schedule) if plan else ""
    return schedule


@router.get("/model")
def model() -> dict:
    """Fleet-pooled degradation coefficients (data-derived cycle vs calendar
    fade rates per chemistry)."""
    return {"pooled": pooled.get_pooled_model()}


@router.get("/eval")
def evaluation() -> dict:
    """Degradation-prediction accuracy: SoH MAE/RMSE, RUL error, and pooled
    coefficient recovery vs the ground-truth trajectories."""
    return run_all()


@router.get("/validation")
def validation() -> dict:
    """Real-data validation of the model against the NASA battery aging dataset:
    model adequacy (in-sample fit) + knee-onset SoH/RUL forecast accuracy."""
    return nasa_evaluate()


@router.get("/validation/cells")
def validation_cells() -> dict:
    """Per-cell real NASA capacity-fade series (for charting the validation)."""
    return {
        "cells": [
            {**nasa.summary(cid), "series": nasa.observed_series(cid)}
            for cid in nasa.cell_ids()
        ]
    }
