import os

os.environ["DATABASE_URL"] = "sqlite://"  # os testes nunca tocam no banco de verdade
os.environ["BCRYPT_ROUNDS"] = "4"  # hash mais rápido só nos testes

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models
from app.database import Base, criar_engine, get_db
from app.main import app
from app.seguranca import hash_senha

SENHA = "Senha@123"

JOAO = {
    "cpf": "111.444.777-35",
    "email": "joao@email.com",
    "nome": "João da Silva",
    "data_nascimento": "1990-05-20",
    "senha": SENHA,
}
MARIA = {**JOAO, "cpf": "529.982.247-25", "email": "maria@email.com", "nome": "Maria da Silva"}
PEDRO = {**JOAO, "cpf": "390.533.447-05", "email": "pedro@email.com", "nome": "Pedro Souza"}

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
CASA = {"nome": "Casa", "endereco": "Rua Celso Daniel, 12 - Santo André", "uf": "SP"}


class Api:
    """Cliente de teste com atalhos para criar conta, entrar e chamar a API como alguém."""

    def __init__(self, client: TestClient, sessao):
        self.client = client
        self.sessao = sessao

    def registrar(self, dados: dict) -> dict:
        resposta = self.client.post("/auth/registro", json=dados)
        assert resposta.status_code == 201, resposta.text
        return resposta.json()

    def token(self, email: str, senha: str = SENHA) -> dict:
        resposta = self.client.post("/auth/login", data={"username": email, "password": senha})
        assert resposta.status_code == 200, resposta.text
        return {"Authorization": f"Bearer {resposta.json()['access_token']}"}

    def conta(self, dados: dict) -> dict:
        """Registra e já devolve o cabeçalho de login."""
        self.registrar(dados)
        return self.token(dados["email"])

    def criar_admin_direto(self, email="admin@energia.com", cpf="98765432100") -> dict:
        """O primeiro admin nasce fora da API (no script criar_admin)."""
        with self.sessao() as db:
            db.add(
                models.Usuario(
                    cpf=cpf,
                    email=email,
                    nome="Ana Admin",
                    data_nascimento=date(1985, 3, 10),
                    senha_hash=hash_senha(SENHA),
                    papel=models.PAPEL_ADMIN,
                )
            )
            db.commit()
        return self.token(email)

    def casa(self, auth: dict, dados: dict = CASA) -> dict:
        resposta = self.client.post("/residencias", json=dados, headers=auth)
        assert resposta.status_code == 201, resposta.text
        return resposta.json()

    def eletro(self, auth: dict, residencia_id: int, dados: dict) -> dict:
        resposta = self.client.post(
            f"/residencias/{residencia_id}/eletrodomesticos", json=dados, headers=auth
        )
        assert resposta.status_code == 201, resposta.text
        return resposta.json()

    def convidar(self, auth: dict, residencia_id: int, email: str) -> dict:
        resposta = self.client.post(
            f"/residencias/{residencia_id}/convites", json={"email": email}, headers=auth
        )
        assert resposta.status_code == 201, resposta.text
        return resposta.json()

    def get(self, url, auth=None, **kw):
        return self.client.get(url, headers=auth, **kw)

    def post(self, url, auth=None, **kw):
        return self.client.post(url, headers=auth, **kw)

    def patch(self, url, auth=None, **kw):
        return self.client.patch(url, headers=auth, **kw)

    def put(self, url, auth=None, **kw):
        return self.client.put(url, headers=auth, **kw)

    def delete(self, url, auth=None, **kw):
        return self.client.delete(url, headers=auth, **kw)


@pytest.fixture()
def api():
    """API de teste com um banco SQLite em memória, novo a cada teste."""
    engine = criar_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Sessao = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _get_db():
        db = Sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as client:
        yield Api(client, Sessao)
    app.dependency_overrides.clear()
    engine.dispose()
