"""
Configuração compartilhada dos testes.
O TestClient do FastAPI dispara o lifespan, que inicializa o cache de dados.
"""
import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture(scope="session")
def client():
    """Client reutilizado por toda a sessão — inicializa os dados uma única vez."""
    with TestClient(app) as c:
        yield c
