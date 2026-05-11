"""
Carrega e cacheia todos os dados processados na inicialização da API.
Os dados são lidos uma única vez dos arquivos CSV/GeoJSON e mantidos em memória.
"""
import json
import logging
import os
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).parent.parent.parent / "data" / "processed"))

_cache: dict[str, Any] = {}


def _get_data_dir() -> Path:
    raw = os.getenv("DATA_DIR")
    if raw:
        p = Path(raw)
        return p if p.is_absolute() else (Path(__file__).parent / raw).resolve()
    return Path(__file__).parent.parent.parent / "data" / "processed"


def _load_usinas() -> list[dict]:
    path = _get_data_dir() / "usinas_energia_mapa.csv"
    if not path.exists():
        logger.warning("usinas_energia_mapa.csv não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df = df.rename(columns={
        "Empreendimento": "nome",
        "CEG": "ceg",
        "UF": "uf",
        "Fonte": "fonte",
        "Fase": "fase",
        "Tipo": "tipo",
        "Potência Outorgada (kW)": "potencia_kw",
        "Latitude Decimal": "latitude",
        "Longitude Decimal": "longitude",
        "Município (s)": "municipio",
    })
    # Normaliza nomes de fonte para pesquisa
    df["fonte_norm"] = df["fonte"].str.lower().str.strip()
    df["uf"] = df["uf"].str.upper().str.strip()
    df["fase"] = df["fase"].str.strip()
    df["potencia_kw"] = pd.to_numeric(df["potencia_kw"], errors="coerce")
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    records = df.to_dict(orient="records")
    logger.info("Usinas carregadas: %d registros", len(records))
    return records


def _load_linhas() -> list[dict]:
    path = _get_data_dir() / "linhas_transmissao_mapa.csv"
    if not path.exists():
        logger.warning("linhas_transmissao_mapa não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df["val_niveltensao_kv"] = pd.to_numeric(df["val_niveltensao_kv"], errors="coerce")
    df["val_comprimento"] = pd.to_numeric(df["val_comprimento"], errors="coerce")
    df["lat_de"] = pd.to_numeric(df["lat_de"], errors="coerce")
    df["lon_de"] = pd.to_numeric(df["lon_de"], errors="coerce")
    df["lat_para"] = pd.to_numeric(df["lat_para"], errors="coerce")
    df["lon_para"] = pd.to_numeric(df["lon_para"], errors="coerce")
    df["id_estado_terminalde"] = df["id_estado_terminalde"].str.upper().str.strip()
    records = df.to_dict(orient="records")
    logger.info("Linhas de transmissão carregadas: %d registros", len(records))
    return records


def _load_estados() -> dict:
    path = _get_data_dir() / "estados_scores.geojson"
    if not path.exists():
        logger.warning("estados_scores.geojson não encontrado em %s", path)
        return {"type": "FeatureCollection", "features": []}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    logger.info("Estados carregados: %d features", len(data.get("features", [])))
    return data


def _load_etanol() -> list[dict]:
    path = _get_data_dir().parent / "raw" / "etanol_capacidade_usinas.csv"
    if not path.exists():
        logger.warning("etanol_capacidade_usinas.csv não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["cap_total_m3d"] = pd.to_numeric(df["cap_total_m3d"], errors="coerce")
    records = df.to_dict(orient="records")
    logger.info("Usinas de etanol carregadas: %d registros", len(records))
    return records


def _load_biodiesel() -> list[dict]:
    path = _get_data_dir().parent / "raw" / "biodiesel_capacidade_usinas.csv"
    if not path.exists():
        logger.warning("biodiesel_capacidade_usinas.csv não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["cap_m3d"] = pd.to_numeric(df["cap_m3d"], errors="coerce")
    records = df.to_dict(orient="records")
    logger.info("Usinas de biodiesel carregadas: %d registros", len(records))
    return records


def _load_biometano() -> list[dict]:
    path = _get_data_dir().parent / "raw" / "biometano_capacidade.csv"
    if not path.exists():
        logger.warning("biometano_capacidade.csv não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["capacidade_m3d"] = pd.to_numeric(df["capacidade_m3d"], errors="coerce")
    df["utilizacao_pct"] = pd.to_numeric(df["utilizacao_pct"], errors="coerce")
    records = df.to_dict(orient="records")
    logger.info("Plantas de biometano carregadas: %d registros", len(records))
    return records


def _load_industrias_emais() -> list[dict]:
    path = _get_data_dir().parent / "raw" / "industrias_emais.csv"
    if not path.exists():
        logger.warning("industrias_emais.csv não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["consumo_mwh"] = pd.to_numeric(df["consumo_mwh"], errors="coerce")
    records = df.to_dict(orient="records")
    logger.info("Indústrias eMais (ArcGIS) carregadas: %d registros", len(records))
    return records


def _load_eixos_hidricos() -> list[dict]:
    path = _get_data_dir().parent / "raw" / "siga_eixo_disponivel.csv"
    if not path.exists():
        logger.warning("siga_eixo_disponivel.csv não encontrado em %s", path)
        return []
    df = pd.read_csv(path, low_memory=False)
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["potencia_mw"] = pd.to_numeric(df["potencia_mw"], errors="coerce")
    records = df.to_dict(orient="records")
    logger.info("Eixos hídricos disponíveis carregados: %d registros", len(records))
    return records


def _load_kpis() -> dict:
    path = _get_data_dir() / "kpis_nacionais.json"
    if not path.exists():
        logger.warning("kpis_nacionais.json não encontrado em %s", path)
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    logger.info("KPIs nacionais carregados")
    return data


def _load_h2_projetos() -> dict:
    from . import arcgis_client
    avancados = arcgis_client.query_layer("D__v3_WFL1", 0, cache_ttl=86400)
    planejados = arcgis_client.query_layer("D__v3_WFL1", 1, cache_ttl=86400)
    features = avancados.get("features", []) + planejados.get("features", [])
    logger.info("H2 projetos carregados: %d registros", len(features))
    return {"type": "FeatureCollection", "features": features}


def _load_hubs_h2() -> dict:
    from . import arcgis_client
    data = arcgis_client.query_layer("D__v3_WFL1", 82, cache_ttl=86400)
    logger.info("Hubs H2 carregados: %d registros", len(data.get("features", [])))
    return data


def _load_biomassa_arcgis() -> dict:
    from . import arcgis_client
    existentes = arcgis_client.query_layer("Biomassa_existentes", 1, cache_ttl=86400)
    planejadas = arcgis_client.query_layer("Biomassa_planejada", 1, cache_ttl=86400)
    features = []
    for f in existentes.get("features", []):
        f.setdefault("properties", {})["status"] = "existente"
        features.append(f)
    for f in planejadas.get("features", []):
        f.setdefault("properties", {})["status"] = "planejada"
        features.append(f)
    logger.info("Biomassa ArcGIS carregada: %d registros", len(features))
    return {"type": "FeatureCollection", "features": features}


def _load_gasodutos() -> dict:
    from . import arcgis_client
    escoamento = arcgis_client.query_layer("Gasodutos_de_escoamento", 1, cache_ttl=86400)
    transporte = arcgis_client.query_layer("Gasodutos_de_transporte", 1, cache_ttl=86400)
    features = []
    for f in escoamento.get("features", []):
        f.setdefault("properties", {})["categoria"] = "escoamento"
        features.append(f)
    for f in transporte.get("features", []):
        f.setdefault("properties", {})["categoria"] = "transporte"
        features.append(f)
    logger.info("Gasodutos carregados: %d registros", len(features))
    return {"type": "FeatureCollection", "features": features}


def initialize() -> None:
    """Chamado no startup da API para popular o cache."""
    _cache["usinas"] = _load_usinas()
    _cache["linhas"] = _load_linhas()
    _cache["estados"] = _load_estados()
    _cache["kpis"] = _load_kpis()
    _cache["etanol"] = _load_etanol()
    _cache["biodiesel"] = _load_biodiesel()
    _cache["biometano"] = _load_biometano()
    _cache["eixos_hidricos"] = _load_eixos_hidricos()
    _cache["industrias_emais"] = _load_industrias_emais()

    # Dados ArcGIS REST (datasets pequenos — cacheados na inicialização)
    try:
        _cache["h2_projetos"] = _load_h2_projetos()
        _cache["hubs_h2"] = _load_hubs_h2()
        _cache["biomassa_arcgis"] = _load_biomassa_arcgis()
        _cache["gasodutos"] = _load_gasodutos()
    except Exception as e:
        logger.error("Falha ao carregar dados ArcGIS na inicialização: %s", e)
        _cache.setdefault("h2_projetos", {"type": "FeatureCollection", "features": []})
        _cache.setdefault("hubs_h2", {"type": "FeatureCollection", "features": []})
        _cache.setdefault("biomassa_arcgis", {"type": "FeatureCollection", "features": []})
        _cache.setdefault("gasodutos", {"type": "FeatureCollection", "features": []})

    # Pré-computa filtros disponíveis
    usinas = _cache["usinas"]
    linhas = _cache["linhas"]
    _cache["filtros"] = {
        "tipos_fonte": sorted({r.get("fonte", "") for r in usinas if r.get("fonte")}),
        "ufs": sorted({r.get("uf", "") for r in usinas if r.get("uf")}),
        "fases": sorted({r.get("fase", "") for r in usinas if r.get("fase")}),
        "tensoes_kv": sorted({
            r.get("val_niveltensao_kv")
            for r in linhas
            if r.get("val_niveltensao_kv") is not None and not (isinstance(r.get("val_niveltensao_kv"), float) and pd.isna(r["val_niveltensao_kv"]))
        }),
    }
    logger.info("Cache inicializado com sucesso")


def get_usinas() -> list[dict]:
    return _cache.get("usinas", [])


def get_linhas() -> list[dict]:
    return _cache.get("linhas", [])


def get_estados() -> dict:
    return _cache.get("estados", {"type": "FeatureCollection", "features": []})


def get_kpis() -> dict:
    return _cache.get("kpis", {})


def get_etanol() -> list[dict]:
    return _cache.get("etanol", [])


def get_biodiesel() -> list[dict]:
    return _cache.get("biodiesel", [])


def get_biometano() -> list[dict]:
    return _cache.get("biometano", [])


def get_industrias_emais() -> list[dict]:
    return _cache.get("industrias_emais", [])


def get_eixos_hidricos() -> list[dict]:
    return _cache.get("eixos_hidricos", [])


def get_filtros() -> dict:
    return _cache.get("filtros", {
        "tipos_fonte": [],
        "ufs": [],
        "fases": [],
        "tensoes_kv": [],
    })


def get_h2_projetos() -> dict:
    return _cache.get("h2_projetos", {"type": "FeatureCollection", "features": []})


def get_hubs_h2() -> dict:
    return _cache.get("hubs_h2", {"type": "FeatureCollection", "features": []})


def get_biomassa_arcgis() -> dict:
    return _cache.get("biomassa_arcgis", {"type": "FeatureCollection", "features": []})


def get_gasodutos() -> dict:
    return _cache.get("gasodutos", {"type": "FeatureCollection", "features": []})
