"""
Router do módulo Hidrogênio Verde.
Dados: ArcGIS eMais Energia — D__v3_WFL1 (camadas 0, 1, 82).
"""
from typing import Annotated

from fastapi import APIRouter, Query

from ..services import data_loader

router = APIRouter(prefix="/hidrogenio", tags=["hidrogenio"])


# ---------------------------------------------------------------------------
# /hidrogenio/projetos
# ---------------------------------------------------------------------------

@router.get("/projetos")
async def get_projetos(
    maturidade: Annotated[list[str] | None, Query()] = None,
    responsavel: Annotated[str | None, Query()] = None,
):
    """
    GeoJSON dos projetos de H2 Verde (avançados + planejados).
    Fonte: ArcGIS D__v3_WFL1 camadas 0 e 1.

    Filtros: ?maturidade=Avançado, ?responsavel=Petrobras
    """
    fc = data_loader.get_h2_projetos()
    features = fc.get("features", [])

    if maturidade:
        mat_lower = {m.lower() for m in maturidade}
        features = [
            f for f in features
            if str(f.get("properties", {}).get("Maturidade") or "").lower() in mat_lower
        ]

    if responsavel:
        resp_lower = responsavel.lower()
        features = [
            f for f in features
            if resp_lower in str(f.get("properties", {}).get("Responsável") or "").lower()
        ]

    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# /hidrogenio/hubs
# ---------------------------------------------------------------------------

@router.get("/hubs")
async def get_hubs():
    """
    GeoJSON dos 5 potenciais hubs de H2 Verde.
    Fonte: ArcGIS D__v3_WFL1 camada 82.

    Campos: Região, Potencial_Eólico, Potencial_Solar, LCOH__USD_kgH2_,
            Projetos_H2_Existentes, Projetos_H2_Planejados, Quantidade_de_Indústrias
    """
    return data_loader.get_hubs_h2()


# ---------------------------------------------------------------------------
# /hidrogenio/kpis
# ---------------------------------------------------------------------------

@router.get("/kpis")
async def get_kpis():
    """KPIs agregados dos projetos de H2 Verde."""
    fc = data_loader.get_h2_projetos()
    features = fc.get("features", [])

    por_maturidade: dict[str, int] = {}
    por_responsavel: dict[str, int] = {}
    por_tipo: dict[str, int] = {}

    for f in features:
        props = f.get("properties") or {}
        mat = str(props.get("Maturidade") or "Não informado")
        resp = str(props.get("Responsável") or "Não informado")
        tipo = str(props.get("Tipo") or "Não informado")
        por_maturidade[mat] = por_maturidade.get(mat, 0) + 1
        por_responsavel[resp] = por_responsavel.get(resp, 0) + 1
        por_tipo[tipo] = por_tipo.get(tipo, 0) + 1

    hubs_fc = data_loader.get_hubs_h2()
    hubs = hubs_fc.get("features", [])

    lcoh_vals = []
    for h in hubs:
        props = h.get("properties") or {}
        v = props.get("LCOH__USD_kgH2_")
        try:
            lcoh_vals.append(float(v))
        except (TypeError, ValueError):
            pass

    return {
        "total_projetos": len(features),
        "total_hubs": len(hubs),
        "por_maturidade": dict(sorted(por_maturidade.items(), key=lambda x: -x[1])),
        "por_responsavel": dict(sorted(por_responsavel.items(), key=lambda x: -x[1])),
        "por_tipo": dict(sorted(por_tipo.items(), key=lambda x: -x[1])),
        "lcoh_medio_usd_kg": round(sum(lcoh_vals) / len(lcoh_vals), 2) if lcoh_vals else None,
        "lcoh_min_usd_kg": round(min(lcoh_vals), 2) if lcoh_vals else None,
        "lcoh_max_usd_kg": round(max(lcoh_vals), 2) if lcoh_vals else None,
        "fonte": "ArcGIS eMais Energia — D__v3_WFL1 (camadas 0, 1, 82)",
    }
