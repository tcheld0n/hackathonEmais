"""
Router de KPIs nacionais.
"""
from fastapi import APIRouter

from ..models.common import KPI
from ..services import data_loader

router = APIRouter(prefix="/infraestrutura", tags=["kpis"])


@router.get("/kpis", response_model=list[KPI])
async def get_kpis():
    """KPIs nacionais de energia renovável."""
    raw = data_loader.get_kpis()
    labels = raw.get("labels", {})
    unidades = raw.get("unidades", {})

    kpis: list[KPI] = []
    skip_keys = {"labels", "unidades"}
    for key, value in raw.items():
        if key in skip_keys:
            continue
        if not isinstance(value, (int, float)):
            continue
        kpis.append(KPI(
            key=key,
            label=labels.get(key, key),
            value=float(value),
            unit=unidades.get(key, ""),
        ))
    return kpis
