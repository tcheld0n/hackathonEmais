"""
Router do módulo PID — Score de Viabilidade de Descarbonização.

O score é calculado em tempo real com base em:
1. Proximidade a fontes de energia renovável (usinas no raio)
2. Capacidade total renovável acessível no raio
3. Diversidade de fontes (solar, eólica, hídrica)
4. Fator de emissão setorial da indústria (proxy)
"""
import math
from typing import Annotated

from fastapi import APIRouter, Query

from ..services import data_loader

router = APIRouter(prefix="/pid", tags=["pid"])

# Fator de emissão relativo por setor (proxy — maior = mais urgente descarbonizar)
FATOR_EMISSAO = {
    "Aço": 2.2,
    "Cimenteira": 2.1,
    "Alumínio": 1.9,
    "Fertilizantes": 1.7,
    "Química": 1.4,
    "Vidro": 1.3,
    "Alimentícia": 1.0,
    "Biocombustíveis": 0.6,
    "default": 1.0,
}

# Fontes consideradas renováveis para o score
FONTES_RENOVAVEIS = {"UFV", "EOL", "UHE", "PCH", "CGH"}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância em km entre dois pontos usando fórmula de Haversine."""
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(d_lon / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))


def _valid(val) -> float | None:
    try:
        f = float(val)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _fontes_no_raio(lat: float, lon: float, raio_km: float) -> list[dict]:
    """Retorna usinas renováveis dentro do raio, ordenadas por distância."""
    usinas = data_loader.get_usinas()
    proximas = []
    for u in usinas:
        fonte = u.get("fonte_norm") or (u.get("fonte") or "").upper()
        if fonte.upper() not in FONTES_RENOVAVEIS:
            continue
        u_lat = _valid(u.get("latitude"))
        u_lon = _valid(u.get("longitude"))
        if not (u_lat and u_lon):
            continue
        dist = _haversine_km(lat, lon, u_lat, u_lon)
        if dist <= raio_km:
            proximas.append({
                "nome": u.get("nome"),
                "fonte": u.get("fonte"),
                "uf": u.get("uf"),
                "municipio": u.get("municipio"),
                "potencia_kw": _valid(u.get("potencia_kw")),
                "fase": u.get("fase"),
                "lat": u_lat,
                "lon": u_lon,
                "distancia_km": round(dist, 2),
            })
    proximas.sort(key=lambda x: x["distancia_km"])
    return proximas


def _calcular_score(
    fontes: list[dict],
    setor: str,
    raio_km: float,
    consumo_mwh: float,
) -> dict:
    """
    Score composto de viabilidade de descarbonização (0–100).

    Componentes:
    - Proximidade (40%): inverso da distância média das 5 fontes mais próximas
    - Capacidade (35%): potência total acessível vs. consumo da indústria
    - Diversidade (15%): número de tipos distintos de fonte no raio
    - Urgência setorial (10%): fator de emissão do setor
    """
    if not fontes:
        return {
            "score_total": 0,
            "componentes": {
                "proximidade": 0,
                "capacidade": 0,
                "diversidade": 0,
                "urgencia_setorial": 0,
            },
            "interpretacao": "Nenhuma fonte renovável encontrada no raio.",
        }

    # Componente 1 — Proximidade (0–40)
    top5 = fontes[:5]
    dist_media = sum(f["distancia_km"] for f in top5) / len(top5)
    score_prox = max(0, 40 * (1 - dist_media / raio_km))

    # Componente 2 — Capacidade (0–35)
    potencia_total_mw = sum((f.get("potencia_kw") or 0) for f in fontes) / 1000
    if consumo_mwh > 0:
        ratio = min(potencia_total_mw / (consumo_mwh / 8760), 3)  # MW vs MW médio
        score_cap = min(35, 35 * ratio / 3)
    else:
        score_cap = 20  # default se consumo desconhecido

    # Componente 3 — Diversidade (0–15)
    tipos_distintos = len({f["fonte"] for f in fontes if f.get("fonte")})
    score_div = min(15, tipos_distintos * 5)

    # Componente 4 — Urgência setorial (0–10)
    fator = FATOR_EMISSAO.get(setor, FATOR_EMISSAO["default"])
    score_urgencia = min(10, fator * 10 / 2.2)

    score_total = round(score_prox + score_cap + score_div + score_urgencia, 1)

    if score_total >= 70:
        interpretacao = "Alta viabilidade — forte infraestrutura renovável no entorno."
    elif score_total >= 45:
        interpretacao = "Viabilidade moderada — fontes disponíveis, mas capacidade limitada."
    elif score_total >= 20:
        interpretacao = "Viabilidade baixa — poucas fontes renováveis acessíveis no raio."
    else:
        interpretacao = "Inviável neste raio — considere ampliar o raio de busca."

    return {
        "score_total": score_total,
        "componentes": {
            "proximidade": round(score_prox, 1),
            "capacidade": round(score_cap, 1),
            "diversidade": round(score_div, 1),
            "urgencia_setorial": round(score_urgencia, 1),
        },
        "interpretacao": interpretacao,
    }


# ---------------------------------------------------------------------------
# GET /pid/score
# ---------------------------------------------------------------------------

@router.get("/score")
async def get_score(
    lat: float = Query(..., description="Latitude da indústria"),
    lon: float = Query(..., description="Longitude da indústria"),
    raio_km: float = Query(default=100, ge=10, le=500, description="Raio de busca em km"),
    setor: str = Query(default="default", description="Setor industrial"),
    consumo_mwh: float = Query(default=0, ge=0, description="Consumo anual em MWh"),
):
    """
    Calcula o Score de Viabilidade de Descarbonização para uma localização.

    Retorna:
    - Score composto (0–100)
    - Fontes renováveis encontradas no raio (GeoJSON)
    - KPIs de infraestrutura renovável acessível
    - Ranking das 10 fontes mais próximas

    Exemplo: `/pid/score?lat=-23.5&lon=-46.6&raio_km=150&setor=Aço&consumo_mwh=50000`
    """
    fontes = _fontes_no_raio(lat, lon, raio_km)
    score = _calcular_score(fontes, setor, raio_km, consumo_mwh)

    potencia_total_mw = sum((f.get("potencia_kw") or 0) for f in fontes) / 1000
    tipos = {}
    for f in fontes:
        t = f.get("fonte", "?")
        tipos[t] = tipos.get(t, 0) + 1

    features_geojson = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [f["lon"], f["lat"]]},
            "properties": {k: v for k, v in f.items() if k not in ("lat", "lon")},
        }
        for f in fontes
    ]

    return {
        "input": {
            "lat": lat,
            "lon": lon,
            "raio_km": raio_km,
            "setor": setor,
            "consumo_mwh": consumo_mwh,
        },
        "score": score,
        "infraestrutura": {
            "total_fontes": len(fontes),
            "potencia_total_mw": round(potencia_total_mw, 1),
            "por_tipo": tipos,
            "fonte_mais_proxima": fontes[0] if fontes else None,
            "distancia_minima_km": fontes[0]["distancia_km"] if fontes else None,
        },
        "ranking_top10": fontes[:10],
        "fontes_geojson": {
            "type": "FeatureCollection",
            "features": features_geojson,
        },
    }


# ---------------------------------------------------------------------------
# GET /pid/analise
# ---------------------------------------------------------------------------

@router.get("/analise")
async def get_analise(
    lat: float = Query(...),
    lon: float = Query(...),
    raio_km: float = Query(default=100, ge=10, le=500),
):
    """
    Análise resumida de infraestrutura renovável para uma localização.
    Mais leve que /pid/score — sem cálculo de score completo.
    """
    fontes = _fontes_no_raio(lat, lon, raio_km)

    por_tipo: dict[str, dict] = {}
    for f in fontes:
        t = f.get("fonte", "?")
        if t not in por_tipo:
            por_tipo[t] = {"count": 0, "potencia_mw": 0.0, "dist_min_km": float("inf")}
        por_tipo[t]["count"] += 1
        por_tipo[t]["potencia_mw"] += (f.get("potencia_kw") or 0) / 1000
        por_tipo[t]["dist_min_km"] = min(por_tipo[t]["dist_min_km"], f["distancia_km"])

    for v in por_tipo.values():
        v["potencia_mw"] = round(v["potencia_mw"], 1)
        if v["dist_min_km"] == float("inf"):
            v["dist_min_km"] = None

    return {
        "raio_km": raio_km,
        "total_fontes_renovaveis": len(fontes),
        "por_tipo": por_tipo,
        "potencia_total_mw": round(sum((f.get("potencia_kw") or 0) for f in fontes) / 1000, 1),
    }


# ---------------------------------------------------------------------------
# GET /pid/ranking
# ---------------------------------------------------------------------------

@router.get("/ranking")
async def get_ranking(
    raio_km: float = Query(default=100, ge=10, le=300),
    limit: int = Query(default=20, ge=1, le=100),
):
    """
    Ranking dos estados por score médio de viabilidade de descarbonização.
    Calcula o score para o centroide de cada estado.
    """
    estados = data_loader.get_estados()
    ranking = []

    for feat in estados.get("features", []):
        props = feat.get("properties", {})
        geom = feat.get("geometry", {})

        # Calcula centróide simples do polígono
        coords = geom.get("coordinates", [])
        if geom.get("type") == "Polygon" and coords:
            all_pts = coords[0]
        elif geom.get("type") == "MultiPolygon" and coords:
            all_pts = coords[0][0]
        else:
            continue

        if not all_pts:
            continue

        c_lon = sum(p[0] for p in all_pts) / len(all_pts)
        c_lat = sum(p[1] for p in all_pts) / len(all_pts)

        fontes = _fontes_no_raio(c_lat, c_lon, raio_km)
        score = _calcular_score(fontes, "default", raio_km, 0)

        ranking.append({
            "uf": props.get("uf"),
            "estado": props.get("estado"),
            "regiao": props.get("regiao"),
            "score_pid": score["score_total"],
            "score_p7": props.get("score_p7"),
            "score_p8": props.get("score_p8"),
            "fontes_no_raio": len(fontes),
            "potencia_mw_no_raio": round(
                sum((f.get("potencia_kw") or 0) for f in fontes) / 1000, 1
            ),
            "interpretacao": score["interpretacao"],
        })

    ranking.sort(key=lambda x: -(x["score_pid"] or 0))
    return {
        "raio_km": raio_km,
        "total_estados": len(ranking),
        "ranking": ranking[:limit],
    }
