"""
Router do módulo Infraestrutura.
Todos os endpoints retornam dados em cache — sem I/O em cada request.
"""
import math
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response

from ..models.common import FiltrosDisponiveis, GeoJSONFeatureCollection
from ..services import data_loader, arcgis_client

router = APIRouter(prefix="/infraestrutura", tags=["infraestrutura"])

_EMPTY_FC: dict[str, Any] = {"type": "FeatureCollection", "features": []}


def _is_valid(val: Any) -> bool:
    """Retorna False para None e float NaN."""
    if val is None:
        return False
    if isinstance(val, float) and math.isnan(val):
        return False
    return True


def _get_uf_from_props(props: dict) -> str:
    for key in ("UF", "uf", "Estado", "estado", "ESTADO"):
        val = props.get(key)
        if val:
            return str(val).strip().upper()
    return ""


# ---------------------------------------------------------------------------
# /infraestrutura/filtros
# ---------------------------------------------------------------------------

@router.get("/filtros", response_model=FiltrosDisponiveis)
async def get_filtros():
    """Valores únicos disponíveis para os filtros de usinas e linhas."""
    f = data_loader.get_filtros()
    return FiltrosDisponiveis(
        tipos_fonte=f.get("tipos_fonte", []),
        ufs=f.get("ufs", []),
        fases=f.get("fases", []),
        tensoes_kv=[v for v in f.get("tensoes_kv", []) if _is_valid(v)],
    )


# ---------------------------------------------------------------------------
# /infraestrutura/estados
# ---------------------------------------------------------------------------

@router.get("/estados")
async def get_estados():
    """GeoJSON dos estados brasileiros com scores P7 e P8."""
    return data_loader.get_estados()


# ---------------------------------------------------------------------------
# /infraestrutura/usinas
# ---------------------------------------------------------------------------

@router.get("/usinas")
async def get_usinas(
    uf: Annotated[list[str] | None, Query()] = None,
    tipo: Annotated[list[str] | None, Query()] = None,
    fase: Annotated[list[str] | None, Query()] = None,
    bbox: Annotated[str | None, Query(description="lon_min,lat_min,lon_max,lat_max")] = None,
    limit: int = Query(default=5000, ge=1, le=25000),
):
    """
    GeoJSON das usinas de energia.

    Filtros:
    - `uf`: ex. `?uf=SP&uf=MG`
    - `tipo`: ex. `?tipo=UFV` (Usina Fotovoltaica)
    - `fase`: ex. `?fase=Operação`
    - `bbox`: `lon_min,lat_min,lon_max,lat_max`
    - `limit`: máximo de features retornadas (padrão 5000)
    """
    records = data_loader.get_usinas()

    # Normaliza filtros para comparação case-insensitive
    ufs_upper = {u.upper() for u in uf} if uf else None
    tipos_lower = {t.lower() for t in tipo} if tipo else None
    fases_lower = {f.lower() for f in fase} if fase else None

    bbox_vals: tuple[float, float, float, float] | None = None
    if bbox:
        try:
            parts = [float(x) for x in bbox.split(",")]
            if len(parts) == 4:
                bbox_vals = (parts[0], parts[1], parts[2], parts[3])
        except ValueError:
            bbox_vals = None

    features = []
    for r in records:
        if ufs_upper and r.get("uf", "").upper() not in ufs_upper:
            continue
        fonte_norm = r.get("fonte_norm") or (r.get("fonte") or "").lower()
        if tipos_lower and fonte_norm not in tipos_lower:
            continue
        fase_norm = (r.get("fase") or "").lower()
        if fases_lower and fase_norm not in fases_lower:
            continue

        lat = r.get("latitude")
        lon = r.get("longitude")
        if not (_is_valid(lat) and _is_valid(lon)):
            continue

        if bbox_vals:
            lon_min, lat_min, lon_max, lat_max = bbox_vals
            if not (lon_min <= lon <= lon_max and lat_min <= lat <= lat_max):
                continue

        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "nome": r.get("nome"),
                "ceg": r.get("ceg"),
                "uf": r.get("uf"),
                "fonte": r.get("fonte"),
                "fase": r.get("fase"),
                "tipo": r.get("tipo"),
                "potencia_kw": r.get("potencia_kw") if _is_valid(r.get("potencia_kw")) else None,
                "municipio": r.get("municipio"),
            },
        })
        if len(features) >= limit:
            break

    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# /infraestrutura/linhas-transmissao
# ---------------------------------------------------------------------------

@router.get("/linhas-transmissao")
async def get_linhas_transmissao(
    tensao_kv: Annotated[list[float] | None, Query()] = None,
    uf: Annotated[list[str] | None, Query()] = None,
    limit: int = Query(default=3000, ge=1, le=10000),
):
    """
    GeoJSON das linhas de transmissão (geometria LineString entre subestações).

    Filtros:
    - `tensao_kv`: ex. `?tensao_kv=230&tensao_kv=500`
    - `uf`: UF de origem
    - `limit`: máximo de features (padrão 3000)
    """
    records = data_loader.get_linhas()
    tensoes_set = set(tensao_kv) if tensao_kv else None
    ufs_upper = {u.upper() for u in uf} if uf else None

    features = []
    seen: set[str] = set()

    for r in records:
        tensao = r.get("val_niveltensao_kv")
        if not _is_valid(tensao):
            continue
        if tensoes_set and tensao not in tensoes_set:
            continue

        uf_de = r.get("id_estado_terminalde", "")
        if ufs_upper and uf_de not in ufs_upper:
            continue

        lat_de = r.get("lat_de")
        lon_de = r.get("lon_de")
        lat_para = r.get("lat_para")
        lon_para = r.get("lon_para")
        if not all(_is_valid(v) for v in [lat_de, lon_de, lat_para, lon_para]):
            continue

        # Deduplica por equipamento
        cod = r.get("cod_equipamento", "")
        if cod and cod in seen:
            continue
        if cod:
            seen.add(cod)

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": [[lon_de, lat_de], [lon_para, lat_para]],
            },
            "properties": {
                "nome": r.get("nom_linhadetransmissao"),
                "tensao_kv": tensao,
                "uf_de": uf_de,
                "uf_para": r.get("id_estado_terminalpara"),
                "operadora": r.get("nom_agenteproprietario"),
                "comprimento_km": r.get("val_comprimento") if _is_valid(r.get("val_comprimento")) else None,
                "subestacao_de": r.get("nom_subestacao_de"),
                "subestacao_para": r.get("nom_subestacao_para"),
            },
        })
        if len(features) >= limit:
            break

    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# Camadas sem dados ainda — retornam FeatureCollection vazia
# ---------------------------------------------------------------------------

@router.get("/hubs-descarbonizacao")
async def get_hubs():
    """
    GeoJSON dos 5 potenciais hubs de H2 Verde.
    Fonte: ArcGIS D__v3_WFL1 camada 82.
    """
    return data_loader.get_hubs_h2()


@router.get("/biomassa")
async def get_biomassa(
    status: Annotated[str | None, Query(description="existente | planejada")] = None,
    uf: Annotated[list[str] | None, Query()] = None,
):
    """
    GeoJSON das usinas de biomassa (existentes + planejadas).
    Fonte: ArcGIS Biomassa_existentes e Biomassa_planejada.
    """
    fc = data_loader.get_biomassa_arcgis()
    features = fc.get("features", [])

    if status:
        features = [f for f in features if f.get("properties", {}).get("status") == status]

    if uf:
        ufs_upper = {u.upper() for u in uf}
        features = [
            f for f in features
            if str(f.get("properties", {}).get("nome") or "").upper()[:2] in ufs_upper
            or _get_uf_from_props(f.get("properties", {})) in ufs_upper
        ]

    return {"type": "FeatureCollection", "features": features}


@router.get("/gas")
async def get_gas(
    categoria: Annotated[str | None, Query(description="escoamento | transporte")] = None,
):
    """
    GeoJSON dos gasodutos brasileiros (escoamento + transporte).
    Fonte: ArcGIS Gasodutos_de_escoamento e Gasodutos_de_transporte.
    """
    fc = data_loader.get_gasodutos()
    features = fc.get("features", [])

    if categoria:
        features = [f for f in features if f.get("properties", {}).get("categoria") == categoria]

    return {"type": "FeatureCollection", "features": features}


@router.get("/irradiacao-solar")
async def get_irradiacao_solar(
    bbox: Annotated[str | None, Query(description="lon_min,lat_min,lon_max,lat_max")] = None,
):
    """
    GeoJSON de irradiação solar direta (LABREN/CCST/INPE).
    Fonte: ArcGIS D__v3_WFL1 camada 20.
    Filtro por bbox recomendado para reduzir volume (~1000+ polígonos).
    """
    geometry_filter = None
    if bbox:
        try:
            parts = [float(x) for x in bbox.split(",")]
            if len(parts) == 4:
                lon_min, lat_min, lon_max, lat_max = parts
                geometry_filter = {
                    "geometry": f"{lon_min},{lat_min},{lon_max},{lat_max}",
                    "geometryType": "esriGeometryEnvelope",
                    "spatialRel": "esriSpatialRelIntersects",
                }
        except ValueError:
            pass

    return arcgis_client.query_layer(
        "D__v3_WFL1", 20,
        out_fields="FID,ID,ANNUAL,JAN,FEB,MAR,APR,MAY,JUN,JUL,AUG,SEP,OCT,NOV,DEC",
        return_geometry=True,
        cache_ttl=3600.0,
        geometry_filter=geometry_filter,
    )


@router.get("/eixos-hidricos")
async def get_eixos_hidricos(
    uf: Annotated[list[str] | None, Query()] = None,
):
    """
    GeoJSON dos eixos hídricos disponíveis para aproveitamento (471 UHEs potenciais — ANEEL SIGA).
    Filtro: `?uf=PA`
    """
    records = data_loader.get_eixos_hidricos()
    ufs_upper = {u.upper() for u in uf} if uf else None

    features = []
    for r in records:
        try:
            lat = float(r.get("lat"))
            lon = float(r.get("lon"))
        except (TypeError, ValueError):
            continue
        if math.isnan(lat) or math.isnan(lon):
            continue
        uf_val = str(r.get("uf", "")).strip().upper()
        if ufs_upper and uf_val not in ufs_upper:
            continue
        potencia = r.get("potencia_mw")
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "nome": r.get("nome"),
                "tipo": r.get("tipo", "UHE"),
                "status": r.get("status", "Eixo Disponível"),
                "potencia_mw": float(potencia) if potencia and not math.isnan(float(potencia)) else None,
                "rio": r.get("rio"),
                "uf": uf_val,
                "sub_bacia": r.get("sub_bacia"),
            },
        })
    return {"type": "FeatureCollection", "features": features}


@router.get("/camadas")
async def get_camadas():
    """Metadados das camadas disponíveis."""
    usinas = data_loader.get_usinas()
    linhas = data_loader.get_linhas()
    estados = data_loader.get_estados()
    return [
        {
            "id": "usinas",
            "label": "Usinas de Energia",
            "modulo": "infraestrutura",
            "tipo_geometria": "point",
            "count": len(usinas),
            "fonte": "ANEEL SIGA",
            "disponivel": len(usinas) > 0,
        },
        {
            "id": "linhas-transmissao",
            "label": "Linhas de Transmissão",
            "modulo": "infraestrutura",
            "tipo_geometria": "line",
            "count": len(linhas),
            "fonte": "ONS Open Data",
            "disponivel": len(linhas) > 0,
        },
        {
            "id": "estados",
            "label": "Estados Brasileiros",
            "modulo": "infraestrutura",
            "tipo_geometria": "polygon",
            "count": len(estados.get("features", [])),
            "fonte": "IBGE / Processado",
            "disponivel": len(estados.get("features", [])) > 0,
        },
        {
            "id": "hubs-descarbonizacao",
            "label": "Hubs de Descarbonização",
            "modulo": "infraestrutura",
            "tipo_geometria": "point",
            "count": 0,
            "fonte": "eMais Energia (pendente)",
            "disponivel": False,
        },
        {
            "id": "biomassa",
            "label": "Biomassa",
            "modulo": "infraestrutura",
            "tipo_geometria": "point",
            "count": 0,
            "fonte": "Pendente",
            "disponivel": False,
        },
        {
            "id": "gas",
            "label": "Gás e Gasodutos",
            "modulo": "infraestrutura",
            "tipo_geometria": "line",
            "count": 0,
            "fonte": "Pendente",
            "disponivel": False,
        },
    ]
