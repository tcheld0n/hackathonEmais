"""Testes do módulo Score PID de Descarbonização."""


SP_LAT, SP_LON = -23.55, -46.63  # São Paulo


def test_score_retorna_estrutura(client):
    r = client.get(f"/pid/score?lat={SP_LAT}&lon={SP_LON}&raio_km=150&setor=Aço&consumo_mwh=500000")
    assert r.status_code == 200
    body = r.json()
    assert "score_total" in body
    assert 0 <= body["score_total"] <= 100
    assert "componentes" in body
    assert "fontes_no_raio" in body


def test_score_sao_paulo_aco_alto(client):
    """SP com raio 150 km e setor Aço deve retornar score elevado (≥ 70)."""
    r = client.get(f"/pid/score?lat={SP_LAT}&lon={SP_LON}&raio_km=150&setor=Aço&consumo_mwh=500000")
    assert r.json()["score_total"] >= 70


def test_score_sem_fontes_retorna_zero(client):
    """Ponto no oceano deve ter score muito baixo (sem fontes renováveis próximas)."""
    r = client.get("/pid/score?lat=-30.0&lon=-50.0&raio_km=5&setor=Aço&consumo_mwh=1")
    assert r.status_code == 200
    assert r.json()["score_total"] == 0


def test_analise_shape(client):
    r = client.get(f"/pid/analise?lat={SP_LAT}&lon={SP_LON}&raio_km=100")
    assert r.status_code == 200
    body = r.json()
    assert "total_fontes" in body
    assert "por_tipo" in body


def test_ranking_shape(client):
    r = client.get("/pid/ranking?raio_km=100&limit=5")
    assert r.status_code == 200
    items = r.json()
    assert len(items) <= 5
    assert "estado" in items[0]
    assert "score" in items[0]


def test_ranking_ordenado(client):
    """Ranking deve estar em ordem decrescente de score."""
    r = client.get("/pid/ranking?raio_km=100")
    scores = [i["score"] for i in r.json()]
    assert scores == sorted(scores, reverse=True)
