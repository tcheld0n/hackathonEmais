from pydantic import BaseModel


class UsinaProperties(BaseModel):
    nome: str
    ceg: str | None
    uf: str
    fonte: str
    fase: str
    tipo: str
    potencia_kw: float | None
    latitude: float | None
    longitude: float | None
    municipio: str | None


class LinhaTransmissaoProperties(BaseModel):
    nome: str | None
    tensao_kv: float
    uf_de: str | None
    uf_para: str | None
    operadora: str | None
    comprimento_km: float | None
    lat_de: float | None
    lon_de: float | None
    lat_para: float | None
    lon_para: float | None


class EstadoProperties(BaseModel):
    uf: str
    estado: str
    regiao: str
    score_p7: float | None
    score_p8: float | None
    classe_p7: str | None
    capacidade_mw: float | None
    fonte_predominante: str | None
    rank_nacional: int | None
    popup_narrativa: str | None
