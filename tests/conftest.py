import os

os.environ["DATABASE_URL"] = "sqlite://"  # os testes nunca tocam no banco de verdade

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, criar_engine, get_db
from app.main import app


@pytest.fixture()
def client():
    """Cliente HTTP de teste com um banco SQLite em memória, novo a cada teste."""
    engine = criar_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


CLIENTE = {
    "cpf": "111.444.777-35",
    "email": "joao@email.com",
    "nome": "João da Silva",
    "endereco": "Rua Celso Daniel, 12 - Santo André",
    "data_nascimento": "1990-05-20",
}

CHUVEIRO = {
    "nome": "Chuveiro elétrico",
    "marca": "Lorenzetti",
    "modelo": "Acqua Ultra",
    "eficiencia": "E",
    "potencia_w": 6800,
    "horas_uso_dia": 0.5,
}

GELADEIRA = {
    "nome": "Geladeira",
    "marca": "Brastemp",
    "modelo": "BRM44HK",
    "eficiencia": "A",
    "potencia_w": 75,
    "horas_uso_dia": 24,
}
