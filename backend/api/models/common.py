from pydantic import BaseModel
from typing import Any


class GeoJSONGeometry(BaseModel):
    type: str
    coordinates: Any


class GeoJSONFeature(BaseModel):
    type: str = "Feature"
    geometry: GeoJSONGeometry | None
    properties: dict[str, Any]


class GeoJSONFeatureCollection(BaseModel):
    type: str = "FeatureCollection"
    features: list[GeoJSONFeature]


class KPI(BaseModel):
    key: str
    label: str
    value: float
    unit: str


class FiltrosDisponiveis(BaseModel):
    tipos_fonte: list[str]
    ufs: list[str]
    fases: list[str]
    tensoes_kv: list[float]
