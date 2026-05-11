"""
Cliente genérico para consumo de ArcGIS REST FeatureServer/MapServer.
Suporta paginação automática (max 2000 por request) e cache TTL em memória.
"""
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

BASE_URL = "https://services6.arcgis.com/I9CTS4kjOw8Dsslu/arcgis/rest/services"

_ttl_cache: dict[str, tuple[float, Any]] = {}

_client: httpx.Client | None = None


def _get_client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=30.0)
    return _client


def _cache_get(key: str, ttl_seconds: float) -> Any | None:
    entry = _ttl_cache.get(key)
    if entry is None:
        return None
    ts, data = entry
    if time.time() - ts > ttl_seconds:
        del _ttl_cache[key]
        return None
    return data


def _cache_set(key: str, data: Any) -> None:
    _ttl_cache[key] = (time.time(), data)


def query_layer(
    service: str,
    layer_id: int,
    where: str = "1=1",
    out_fields: str = "*",
    return_geometry: bool = True,
    out_sr: int = 4326,
    result_record_count: int = 2000,
    cache_ttl: float = 3600.0,
    geometry_filter: dict | None = None,
) -> dict:
    """
    Busca todos os registros de uma camada ArcGIS FeatureServer com paginação.
    Retorna GeoJSON FeatureCollection.
    """
    cache_key = f"{service}/{layer_id}:{where}:{out_fields}:{return_geometry}:{geometry_filter}"
    cached = _cache_get(cache_key, cache_ttl)
    if cached is not None:
        return cached

    url = f"{BASE_URL}/{service}/FeatureServer/{layer_id}/query"
    all_features: list[dict] = []
    offset = 0
    client = _get_client()

    while True:
        params: dict[str, Any] = {
            "where": where,
            "outFields": out_fields,
            "returnGeometry": str(return_geometry).lower(),
            "outSR": out_sr,
            "f": "geojson",
            "resultRecordCount": result_record_count,
            "resultOffset": offset,
        }
        if geometry_filter:
            params["geometry"] = geometry_filter.get("geometry", "")
            params["geometryType"] = geometry_filter.get("geometryType", "esriGeometryEnvelope")
            params["spatialRel"] = geometry_filter.get("spatialRel", "esriSpatialRelIntersects")

        try:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
        except (httpx.HTTPError, ValueError) as e:
            logger.error("ArcGIS query falhou: %s/%d offset=%d — %s", service, layer_id, offset, e)
            break

        features = data.get("features", [])
        if not features:
            break

        all_features.extend(features)
        logger.debug("ArcGIS %s/%d: offset=%d, batch=%d, total=%d", service, layer_id, offset, len(features), len(all_features))

        if len(features) < result_record_count:
            break
        offset += len(features)

    result = {"type": "FeatureCollection", "features": all_features}
    _cache_set(cache_key, result)
    logger.info("ArcGIS %s/%d: %d features carregadas", service, layer_id, len(all_features))
    return result


def query_external_layer(
    full_url: str,
    layer_id: int,
    where: str = "1=1",
    out_fields: str = "*",
    return_geometry: bool = True,
    out_sr: int = 4326,
    result_record_count: int = 2000,
    cache_ttl: float = 3600.0,
) -> dict:
    """
    Busca de um MapServer/FeatureServer externo (ex: EPE).
    """
    cache_key = f"ext:{full_url}/{layer_id}:{where}"
    cached = _cache_get(cache_key, cache_ttl)
    if cached is not None:
        return cached

    url = f"{full_url}/{layer_id}/query"
    all_features: list[dict] = []
    offset = 0
    client = _get_client()

    while True:
        params: dict[str, Any] = {
            "where": where,
            "outFields": out_fields,
            "returnGeometry": str(return_geometry).lower(),
            "outSR": out_sr,
            "f": "geojson",
            "resultRecordCount": result_record_count,
            "resultOffset": offset,
        }
        try:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
        except (httpx.HTTPError, ValueError) as e:
            logger.error("ArcGIS external query falhou: %s/%d — %s", full_url, layer_id, e)
            break

        features = data.get("features", [])
        if not features:
            break

        all_features.extend(features)
        if len(features) < result_record_count:
            break
        offset += len(features)

    result = {"type": "FeatureCollection", "features": all_features}
    _cache_set(cache_key, result)
    return result
