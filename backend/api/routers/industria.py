"""
Router do módulo Indústria.
Dados reais das 326 indústrias de alta emissão do FeatureService público ArcGIS eMais Energia.
Fonte: https://services6.arcgis.com/I9CTS4kjOw8Dsslu/arcgis/rest/services/Industrias/FeatureServer/0
Campos: FID, Nome_Empre, Estado, Cidade, Industria, Submercado, Atividade, Consumo (MWh)
"""
import math
from typing import Annotated

from fastapi import APIRouter, Query, Response

from ..services import data_loader

router = APIRouter(prefix="/industria", tags=["industria"])

# Setores presentes no dataset real (ArcGIS eMais Energia)
SETORES = ["Aço", "Alimentícia", "Aluminio", "Cimenteira", "Fertilizantes", "Química", "Vidro"]

# Cores do modelo de referência (dashboard ArcGIS)
CORES_SETOR = {
    "Aço": "#E9585A",
    "Alimentícia": "#97F1AA",
    "Aluminio": "#8D46BF",
    "Cimenteira": "#6EBCF0",
    "Fertilizantes": "#E1B251",
    "Química": "#865470",
    "Vidro": "#F65AC1",
}


def _valid_coord(val) -> float | None:
    try:
        f = float(val)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _valid_num(val) -> float | None:
    try:
        f = float(val)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _clean_str(val) -> str | None:
    """Converte NaN do pandas para None, evitando falha no JSON serializer."""
    if val is None:
        return None
    try:
        if isinstance(val, float) and math.isnan(val):
            return None
    except Exception:
        pass
    s = str(val).strip()
    return s if s else None


# ---------------------------------------------------------------------------
# /industria/pontos
# ---------------------------------------------------------------------------

@router.get("/pontos")
async def get_industrias(
    response: Response,
    industria: Annotated[list[str] | None, Query()] = None,
    uf: Annotated[list[str] | None, Query()] = None,
    submercado: Annotated[list[str] | None, Query()] = None,
):
    """
    GeoJSON das 326 indústrias de alta emissão — fonte: ArcGIS eMais Energia (público).

    Campos: nome_empresa, estado, cidade, industria, submercado, atividade, consumo_mwh
    Filtros: ?uf=SP, ?industria=Aço, ?submercado=SE/CO
    """
    response.headers["X-Data-Source"] = "ArcGIS-eMais-Energia"
    response.headers["X-Feature-Service"] = (
        "services6.arcgis.com/I9CTS4kjOw8Dsslu/arcgis/rest/services/Industrias/FeatureServer/0"
    )

    records = data_loader.get_industrias_emais()
    ufs_upper = {u.upper() for u in uf} if uf else None
    setores_lower = {s.lower() for s in industria} if industria else None
    submercados_set = set(submercado) if submercado else None

    features = []
    for r in records:
        lat = _valid_coord(r.get("lat"))
        lon = _valid_coord(r.get("lon"))
        if lat is None or lon is None:
            continue
        if ufs_upper and str(r.get("estado", "")).upper() not in ufs_upper:
            continue
        if setores_lower and str(r.get("industria", "")).lower() not in setores_lower:
            continue
        if submercados_set and r.get("submercado") not in submercados_set:
            continue

        setor = r.get("industria", "")
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "fid": _valid_num(r.get("fid")),
                "nome_empresa": _clean_str(r.get("nome_empresa")),
                "estado": _clean_str(r.get("estado")),
                "cidade": _clean_str(r.get("cidade")),
                "industria": setor,
                "submercado": _clean_str(r.get("submercado")),
                "atividade": _clean_str(r.get("atividade")),
                "consumo_mwh": _valid_num(r.get("consumo_mwh")),
                "cor": CORES_SETOR.get(setor, "#94A3B8"),
            },
        })

    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# /industria/kpis
# ---------------------------------------------------------------------------

@router.get("/kpis")
async def get_industria_kpis(response: Response):
    """KPIs agregados das 326 indústrias reais (ArcGIS eMais Energia)."""
    response.headers["X-Data-Source"] = "ArcGIS-eMais-Energia"
    records = data_loader.get_industrias_emais()

    total = len(records)
    consumo_total = sum(_valid_num(r.get("consumo_mwh")) or 0 for r in records)
    por_setor: dict[str, dict] = {}
    por_uf: dict[str, int] = {}

    for r in records:
        setor = r.get("industria", "Outros")
        consumo = _valid_num(r.get("consumo_mwh")) or 0
        if setor not in por_setor:
            por_setor[setor] = {"count": 0, "consumo_mwh": 0.0, "cor": CORES_SETOR.get(setor, "#94A3B8")}
        por_setor[setor]["count"] += 1
        por_setor[setor]["consumo_mwh"] += consumo

        uf = r.get("estado", "?")
        por_uf[uf] = por_uf.get(uf, 0) + 1

    # Ordena setores por consumo decrescente
    por_setor_ordenado = dict(
        sorted(por_setor.items(), key=lambda x: -x[1]["consumo_mwh"])
    )

    return {
        "total_industrias": total,
        "consumo_total_mwh": round(consumo_total, 2),
        "por_setor": por_setor_ordenado,
        "por_uf": dict(sorted(por_uf.items(), key=lambda x: -x[1])[:10]),
        "setores_disponiveis": SETORES,
        "fonte": "ArcGIS eMais Energia — FeatureService público",
    }


# ---------------------------------------------------------------------------
# /industria/totais — 4 KPIs para o painel flutuante
# ---------------------------------------------------------------------------

@router.get("/totais")
async def get_totais():
    """
    4 indicadores reais de consumo industrial para o painel de destaque.
    Fonte: ArcGIS eMais Energia (FeatureService público) + ANP.
    """
    records = data_loader.get_industrias_emais()
    biometano = data_loader.get_biometano()

    consumo_total = sum(_valid_num(r.get("consumo_mwh")) or 0 for r in records)

    utils = [_valid_num(r.get("utilizacao_pct")) for r in biometano if _valid_num(r.get("utilizacao_pct")) is not None]
    util_media = round(sum(utils) / len(utils), 1) if utils else 0

    por_setor: dict[str, float] = {}
    for r in records:
        setor = r.get("industria", "Outros")
        por_setor[setor] = por_setor.get(setor, 0) + (_valid_num(r.get("consumo_mwh")) or 0)
    setor_top = max(por_setor, key=lambda k: por_setor[k]) if por_setor else "—"

    return [
        {
            "key": "consumo_total",
            "label": "Consumo Total",
            "value": round(consumo_total / 1_000_000, 1),
            "unit": "M MWh",
            "icon": "⚡",
            "fonte": "ArcGIS eMais Energia",
        },
        {
            "key": "total_industrias",
            "label": "Indústrias Mapeadas",
            "value": len(records),
            "unit": "indústrias",
            "icon": "🏭",
            "fonte": "ArcGIS eMais Energia",
        },
        {
            "key": "setor_maior_consumo",
            "label": "Maior Consumidor",
            "value": setor_top,
            "unit": f"{round(por_setor.get(setor_top, 0)/1e6, 1)}M MWh",
            "icon": "🏆",
            "fonte": "ArcGIS eMais Energia",
        },
        {
            "key": "util_biometano",
            "label": "Utilização Biometano",
            "value": util_media,
            "unit": "%",
            "icon": "💧",
            "fonte": "ANP",
        },
    ]


# ---------------------------------------------------------------------------
# /industria/setores
# ---------------------------------------------------------------------------

@router.get("/setores")
async def get_setores():
    """Lista os setores industriais com contagem e consumo real."""
    records = data_loader.get_industrias_emais()
    por_setor: dict[str, dict] = {}
    for r in records:
        setor = r.get("industria", "Outros")
        consumo = _valid_num(r.get("consumo_mwh")) or 0
        if setor not in por_setor:
            por_setor[setor] = {"count": 0, "consumo_mwh": 0.0}
        por_setor[setor]["count"] += 1
        por_setor[setor]["consumo_mwh"] += consumo

    return [
        {
            "setor": s,
            "count": por_setor.get(s, {}).get("count", 0),
            "consumo_mwh": round(por_setor.get(s, {}).get("consumo_mwh", 0), 2),
            "cor": CORES_SETOR.get(s, "#94A3B8"),
            "disponivel": s in por_setor,
        }
        for s in SETORES
    ]
