"""Testes dos endpoints de biocombustíveis (dados ANP)."""


def test_etanol_geojson(client):
    r = client.get("/biocombustiveis/etanol")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 306


def test_biodiesel_geojson(client):
    r = client.get("/biocombustiveis/biodiesel")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 64


def test_biometano_geojson(client):
    r = client.get("/biocombustiveis/biometano")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) > 0


def test_resumo_shape(client):
    r = client.get("/biocombustiveis/resumo")
    assert r.status_code == 200
    body = r.json()
    assert "etanol" in body
    assert "biodiesel" in body
    assert "biometano" in body
    assert body["etanol"]["total_usinas"] == 306
    assert body["biodiesel"]["total_usinas"] == 64
