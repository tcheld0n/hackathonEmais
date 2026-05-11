"""Testes dos endpoints de indústria (dados reais ArcGIS eMais Energia)."""


def test_pontos_total(client):
    r = client.get("/industria/pontos")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 326


def test_pontos_sem_nan(client):
    """Garante que nenhuma propriedade string seja NaN (float) — bug histórico."""
    r = client.get("/industria/pontos")
    for feat in r.json()["features"]:
        for k, v in feat["properties"].items():
            assert v != float("nan"), f"Campo {k} contém NaN"


def test_pontos_filtro_setor(client):
    r = client.get("/industria/pontos?industria=Aluminio")
    assert r.status_code == 200
    fc = r.json()
    assert len(fc["features"]) == 16
    setores = {f["properties"]["industria"] for f in fc["features"]}
    assert setores == {"Aluminio"}


def test_pontos_filtro_uf(client):
    r = client.get("/industria/pontos?uf=SP")
    assert r.status_code == 200
    fc = r.json()
    assert len(fc["features"]) > 0
    ufs = {f["properties"]["estado"] for f in fc["features"]}
    assert ufs == {"SP"}


def test_kpis_shape(client):
    r = client.get("/industria/kpis")
    assert r.status_code == 200
    body = r.json()
    assert body["total_industrias"] == 326
    assert body["consumo_total_mwh"] > 0
    assert "por_setor" in body
    assert "por_uf" in body


def test_totais_shape(client):
    r = client.get("/industria/totais")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 4
    keys = {i["key"] for i in items}
    assert keys == {"consumo_total", "total_industrias", "setor_maior_consumo", "util_biometano"}


def test_setores(client):
    r = client.get("/industria/setores")
    assert r.status_code == 200
    setores = r.json()
    nomes = {s["setor"] for s in setores}
    assert "Aluminio" in nomes
    assert "Aço" in nomes
