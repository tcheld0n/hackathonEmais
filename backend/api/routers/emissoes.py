"""
Router do módulo Emissões CO2.
Dados: ArcGIS D__v3_WFL1 camada 83 (CO2e por município — SEEG 11.0).
Fetch sob demanda com cache TTL de 1h (5.572 registros).
"""
from typing import Annotated

from fastapi import APIRouter, Query

from ..services import arcgis_client

router = APIRouter(prefix="/emissoes", tags=["emissoes"])

_SERVICE = "D__v3_WFL1"
_LAYER_CO2 = 83


def _fetch_co2(uf: str | None = None) -> dict:
    where = "1=1"
    if uf:
        where = f"UPPER(CIDADE) LIKE '%' OR 1=1"
    return arcgis_client.query_layer(
        _SERVICE, _LAYER_CO2,
        where=where,
        out_fields="*",
        return_geometry=True,
        cache_ttl=3600.0,
    )


# ---------------------------------------------------------------------------
# /emissoes/co2-municipios
# ---------------------------------------------------------------------------

@router.get("/co2-municipios")
async def get_co2_municipios(
    uf: Annotated[str | None, Query(description="Filtro por UF (pós-fetch)")] = None,
    min_co2_mt: Annotated[float | None, Query(description="Mínimo CO2e em Mt")] = None,
    limit: int = Query(default=500, ge=1, le=5572),
):
    """
    GeoJSON dos municípios brasileiros com emissões CO2e (SEEG 11.0 — GWP-AR5 2022).
    5.572 registros. Filtros aplicados pós-fetch para manter cache eficiente.

    Campos: CD_MUN, CIDADE, CO2e__t__GWP_AR5, CO2e__Mt__GWP_AR5
    """
    fc = _fetch_co2()
    features = fc.get("features", [])

    if uf:
        uf_upper = uf.upper()
        features = [
            f for f in features
            if str(f.get("properties", {}).get("CD_MUN") or "")[:2] == _uf_to_cod(uf_upper)
            or uf_upper in str(f.get("properties", {}).get("CIDADE") or "").upper()
        ]

    if min_co2_mt is not None:
        features = [
            f for f in features
            if _safe_float(f.get("properties", {}).get("CO2e__Mt__GWP_AR5")) is not None
            and _safe_float(f.get("properties", {}).get("CO2e__Mt__GWP_AR5")) >= min_co2_mt
        ]

    features.sort(
        key=lambda f: _safe_float(f.get("properties", {}).get("CO2e__Mt__GWP_AR5")) or 0,
        reverse=True,
    )

    return {"type": "FeatureCollection", "features": features[:limit]}


# ---------------------------------------------------------------------------
# /emissoes/kpis
# ---------------------------------------------------------------------------

@router.get("/kpis")
async def get_emissoes_kpis():
    """KPIs nacionais de emissões CO2e (SEEG 11.0)."""
    fc = _fetch_co2()
    features = fc.get("features", [])

    total_t = 0.0
    top_municipios: list[dict] = []

    for f in features:
        props = f.get("properties") or {}
        val = _safe_float(props.get("CO2e__t__GWP_AR5"))
        if val is not None:
            total_t += val
            top_municipios.append({
                "municipio": props.get("CIDADE"),
                "cd_mun": props.get("CD_MUN"),
                "co2e_t": val,
                "co2e_mt": _safe_float(props.get("CO2e__Mt__GWP_AR5")),
            })

    top_municipios.sort(key=lambda x: -(x["co2e_t"] or 0))

    return {
        "total_municipios": len(features),
        "total_co2e_mt": round(total_t / 1_000_000, 2),
        "top10_emissores": top_municipios[:10],
        "fonte": "SEEG 11.0 — CO2e (GWP-AR5 2022)",
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_UF_COD = {
    "RO": "11", "AC": "12", "AM": "13", "RR": "14", "PA": "15", "AP": "16",
    "TO": "17", "MA": "21", "PI": "22", "CE": "23", "RN": "24", "PB": "25",
    "PE": "26", "AL": "27", "SE": "28", "BA": "29", "MG": "31", "ES": "32",
    "RJ": "33", "SP": "35", "PR": "41", "SC": "42", "RS": "43", "MS": "50",
    "MT": "51", "GO": "52", "DF": "53",
}


def _uf_to_cod(uf: str) -> str:
    return _UF_COD.get(uf.upper(), "")


def _safe_float(val) -> float | None:
    try:
        f = float(val)
        return f
    except (TypeError, ValueError):
        return None
