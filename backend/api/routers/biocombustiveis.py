"""
Router de Biocombustíveis.
Expõe usinas de etanol, biodiesel e biometano com coordenadas reais.
Todos os dados são da ANP (Agência Nacional do Petróleo, Gás Natural e Biocombustíveis).
"""
import math
from typing import Annotated

from fastapi import APIRouter, Query

from ..services import data_loader

router = APIRouter(prefix="/biocombustiveis", tags=["biocombustiveis"])


def _valid(val) -> bool:
    if val is None:
        return False
    if isinstance(val, float) and math.isnan(val):
        return False
    return True


def _to_float(val):
    try:
        f = float(val)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# /biocombustiveis/etanol
# ---------------------------------------------------------------------------

@router.get("/etanol")
async def get_etanol(
    uf: Annotated[list[str] | None, Query()] = None,
):
    """
    GeoJSON das usinas de etanol (306 registros — ANP).
    Filtro: `?uf=SP`
    """
    records = data_loader.get_etanol()
    ufs_upper = {u.upper() for u in uf} if uf else None

    features = []
    for r in records:
        lat = _to_float(r.get("lat"))
        lon = _to_float(r.get("lon"))
        if not (lat and lon):
            continue
        estado = str(r.get("estado", "")).strip()
        if ufs_upper and estado not in ufs_upper:
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "empresa": r.get("empresa"),
                "estado": estado,
                "municipio": r.get("municipio"),
                "cap_total_m3d": _to_float(r.get("cap_total_m3d")),
                "tipo": "etanol",
            },
        })
    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# /biocombustiveis/biodiesel
# ---------------------------------------------------------------------------

@router.get("/biodiesel")
async def get_biodiesel(
    uf: Annotated[list[str] | None, Query()] = None,
):
    """
    GeoJSON das usinas de biodiesel (64 registros — ANP).
    Filtro: `?uf=MT`
    """
    records = data_loader.get_biodiesel()
    ufs_upper = {u.upper() for u in uf} if uf else None

    features = []
    for r in records:
        lat = _to_float(r.get("lat"))
        lon = _to_float(r.get("lon"))
        if not (lat and lon):
            continue
        estado = str(r.get("estado", "")).strip()
        if ufs_upper and estado not in ufs_upper:
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "empresa": r.get("empresa"),
                "estado": estado,
                "municipio": r.get("municipio"),
                "cap_m3d": _to_float(r.get("cap_m3d")),
                "tipo": "biodiesel",
            },
        })
    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# /biocombustiveis/biometano
# ---------------------------------------------------------------------------

@router.get("/biometano")
async def get_biometano(
    regiao: Annotated[list[str] | None, Query()] = None,
):
    """
    GeoJSON das plantas de biometano comercial (ANP).
    Filtro: `?regiao=SUDESTE`
    """
    records = data_loader.get_biometano()
    regioes_upper = {r.upper() for r in regiao} if regiao else None

    features = []
    for r in records:
        lat = _to_float(r.get("lat"))
        lon = _to_float(r.get("lon"))
        if not (lat and lon):
            continue
        reg = str(r.get("regiao", "")).strip().upper()
        if regioes_upper and reg not in regioes_upper:
            continue
        utilizacao = _to_float(r.get("utilizacao_pct"))
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "empresa": r.get("empresa"),
                "estado": r.get("estado"),
                "municipio": r.get("municipio"),
                "regiao": r.get("regiao"),
                "capacidade_m3d": _to_float(r.get("capacidade_m3d")),
                "capacidade_biogas_m3d": _to_float(r.get("capacidade_biogas_m3d")),
                "utilizacao_pct": utilizacao,
                "tipo": "biometano",
            },
        })
    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# /biocombustiveis/kpis
# ---------------------------------------------------------------------------

@router.get("/kpis")
async def get_biocombustiveis_kpis():
    """KPIs agregados de biocombustíveis (ANP)."""
    etanol = data_loader.get_etanol()
    biodiesel = data_loader.get_biodiesel()
    biometano = data_loader.get_biometano()

    cap_etanol = sum(_to_float(r.get("cap_total_m3d")) or 0 for r in etanol)
    cap_biodiesel = sum(_to_float(r.get("cap_m3d")) or 0 for r in biodiesel)
    cap_biometano = sum(_to_float(r.get("capacidade_m3d")) or 0 for r in biometano)

    return [
        {"key": "usinas_etanol", "label": "Usinas de Etanol", "value": len(etanol), "unit": "usinas"},
        {"key": "cap_etanol_m3d", "label": "Capacidade Etanol", "value": round(cap_etanol, 1), "unit": "m³/dia"},
        {"key": "usinas_biodiesel", "label": "Usinas de Biodiesel", "value": len(biodiesel), "unit": "usinas"},
        {"key": "cap_biodiesel_m3d", "label": "Capacidade Biodiesel", "value": round(cap_biodiesel, 1), "unit": "m³/dia"},
        {"key": "plantas_biometano", "label": "Plantas Biometano", "value": len(biometano), "unit": "plantas"},
        {"key": "cap_biometano_m3d", "label": "Capacidade Biometano", "value": round(cap_biometano, 1), "unit": "m³/dia"},
    ]


# ---------------------------------------------------------------------------
# /biocombustiveis/resumo — card de capacidade total (dados reais ANP)
# ---------------------------------------------------------------------------

@router.get("/resumo")
async def get_resumo():
    """
    Resumo estruturado de capacidade instalada de biocombustíveis — fonte: ANP.

    Retorna blocos com:
    - Etanol: 306 usinas autorizadas, capacidade total instalada
    - Biodiesel: 64 usinas autorizadas, capacidade total instalada
    - Biometano: 492 plantas, capacidade de biometano e biogás, volume processado
      e taxa média de utilização (dados operacionais reais)

    Todos os valores de capacidade são em m³/dia conforme ANP.
    """
    etanol = data_loader.get_etanol()
    biodiesel = data_loader.get_biodiesel()
    biometano = data_loader.get_biometano()

    # --- Etanol ---
    cap_etanol = sum(_to_float(r.get("cap_total_m3d")) or 0 for r in etanol)
    et_por_estado: dict[str, float] = {}
    for r in etanol:
        uf = str(r.get("estado", "?"))
        et_por_estado[uf] = et_por_estado.get(uf, 0) + (_to_float(r.get("cap_total_m3d")) or 0)
    top_et = sorted(et_por_estado.items(), key=lambda x: -x[1])[:5]

    # --- Biodiesel ---
    cap_biodiesel = sum(_to_float(r.get("cap_m3d")) or 0 for r in biodiesel)
    bd_por_estado: dict[str, float] = {}
    for r in biodiesel:
        uf = str(r.get("estado", "?"))
        bd_por_estado[uf] = bd_por_estado.get(uf, 0) + (_to_float(r.get("cap_m3d")) or 0)
    top_bd = sorted(bd_por_estado.items(), key=lambda x: -x[1])[:5]

    # --- Biometano ---
    cap_bm = sum(_to_float(r.get("capacidade_m3d")) or 0 for r in biometano)
    cap_biogas = sum(_to_float(r.get("capacidade_biogas_m3d")) or 0 for r in biometano)
    vol_processado = sum(_to_float(r.get("volume_processado_m3d")) or 0 for r in biometano)
    utils = [_to_float(r.get("utilizacao_pct")) for r in biometano if _to_float(r.get("utilizacao_pct")) is not None]
    util_media = round(sum(utils) / len(utils), 1) if utils else 0

    bm_por_regiao: dict[str, int] = {}
    for r in biometano:
        reg = str(r.get("regiao", "?")).upper()
        bm_por_regiao[reg] = bm_por_regiao.get(reg, 0) + 1

    return {
        "fonte": "ANP — Agência Nacional do Petróleo, Gás Natural e Biocombustíveis",
        "etanol": {
            "total_usinas": len(etanol),
            "capacidade_total_m3d": round(cap_etanol, 0),
            "top5_estados": [{"estado": e, "cap_m3d": round(c, 0)} for e, c in top_et],
        },
        "biodiesel": {
            "total_usinas": len(biodiesel),
            "capacidade_total_m3d": round(cap_biodiesel, 0),
            "top5_estados": [{"estado": e, "cap_m3d": round(c, 0)} for e, c in top_bd],
        },
        "biometano": {
            "total_plantas": len(biometano),
            "capacidade_biometano_m3d": round(cap_bm, 0),
            "capacidade_biogas_m3d": round(cap_biogas, 0),
            "volume_processado_m3d": round(vol_processado, 0),
            "utilizacao_media_pct": util_media,
            "por_regiao": bm_por_regiao,
        },
        "totais": {
            "total_unidades": len(etanol) + len(biodiesel) + len(biometano),
            "capacidade_etanol_biodiesel_m3d": round(cap_etanol + cap_biodiesel, 0),
        },
    }
