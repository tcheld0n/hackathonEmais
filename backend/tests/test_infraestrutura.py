"""Testes dos endpoints de infraestrutura."""


def test_kpis_shape(client):
    r = client.get("/infraestrutura/kpis")
    assert r.status_code == 200
    kpis = r.json()
    assert isinstance(kpis, list)
    assert len(kpis) > 0
    primeiro = kpis[0]
    assert "label" in primeiro
    assert "value" in primeiro


def test_filtros_shape(client):
    r = client.get("/infraestrutura/filtros")
    assert r.status_code == 200
    body = r.json()
    assert "ufs" in body
    assert "tipos_fonte" in body
    assert len(body["ufs"]) >= 26  # pelo menos 26 estados


def test_estados_geojson(client):
    r = client.get("/infraestrutura/estados")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 27


def test_usinas_geojson(client):
    r = client.get("/infraestrutura/usinas")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) > 1000


def test_usinas_filtro_uf(client):
    r = client.get("/infraestrutura/usinas?uf=SP")
    assert r.status_code == 200
    fc = r.json()
    ufs = {f["properties"]["sig_uf"] for f in fc["features"]}
    assert ufs == {"SP"}


def test_usinas_filtro_tipo(client):
    r = client.get("/infraestrutura/usinas?tipo=UFV")
    assert r.status_code == 200
    fc = r.json()
    tipos = {f["properties"].get("dsc_tipo_geracao") for f in fc["features"]}
    assert "UFV" in tipos
    assert len(tipos - {"UFV"}) == 0


def test_linhas_transmissao(client):
    r = client.get("/infraestrutura/linhas-transmissao")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) > 100
