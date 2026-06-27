"""API routes."""
from fastapi import APIRouter, HTTPException

from ..config import get_settings
from ..eval.harness import run_all
from ..models.schema import AssetDetail, AssetSummary, FleetResponse
from ..soh import service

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


@router.get("/eval")
def evaluation() -> dict:
    """Degradation-prediction accuracy: SoH MAE/RMSE + RUL error via temporal
    holdout against the ground-truth trajectories."""
    return run_all()
