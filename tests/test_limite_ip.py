from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app import config, models
from tests.conftest import JOAO, MARIA, SENHA


@pytest.fixture(autouse=True)
def limite_baixo(monkeypatch):
    monkeypatch.setattr(config, "LOGIN_IP_MAX_FALHAS", 3)


def _login(api, email, senha="Errada@123"):
    return api.post("/auth/login", data={"username": email, "password": senha})


def test_ip_trava_depois_de_errar_em_varios_emails(api):
    api.registrar(JOAO)
    for email in ["a@email.com", "b@email.com", "c@email.com"]:
        assert _login(api, email).status_code == 401
    resposta = _login(api, JOAO["email"], SENHA)  # nem a senha certa passa
    assert resposta.status_code == 429
    assert int(resposta.headers["Retry-After"]) > 0


def test_429_nao_revela_se_a_conta_existe(api):
    api.registrar(JOAO)
    for email in ["a@email.com", "b@email.com", "c@email.com"]:
        _login(api, email)
    com_conta, sem_conta = _login(api, JOAO["email"]), _login(api, "ninguem@email.com")
    assert com_conta.status_code == sem_conta.status_code == 429
    assert com_conta.json() == sem_conta.json()


def test_login_certo_nao_zera_o_ip(api):
    api.registrar(JOAO)
    _login(api, "a@email.com")
    _login(api, "b@email.com")
    assert _login(api, JOAO["email"], SENHA).status_code == 200
    _login(api, "c@email.com")
    assert _login(api, JOAO["email"], SENHA).status_code == 429


def test_email_travado_tambem_conta_para_o_ip(api, monkeypatch):
    monkeypatch.setattr(config, "LOGIN_IP_MAX_FALHAS", 7)
    for _ in range(config.LOGIN_MAX_TENTATIVAS):  # 5 falhas: o e-mail trava
        _login(api, JOAO["email"])
    assert _login(api, JOAO["email"]).status_code == 401  # 6ª: e-mail travado
    assert _login(api, JOAO["email"]).status_code == 401  # 7ª: o IP chega ao limite
    assert _login(api, MARIA["email"]).status_code == 429


def test_trava_e_janela_vencem(api):
    api.registrar(JOAO)
    for email in ["a@email.com", "b@email.com", "c@email.com"]:
        _login(api, email)
    with api.sessao() as db:
        por_ip = db.scalar(select(models.TentativaIp))
        por_ip.travado_ate = datetime.now() - timedelta(seconds=1)
        por_ip.janela_inicio = datetime.now() - timedelta(minutes=config.LOGIN_IP_JANELA_MINUTOS + 1)
        db.commit()
    assert _login(api, JOAO["email"], SENHA).status_code == 200
    with api.sessao() as db:
        assert db.scalar(select(models.TentativaIp)).falhas == 0
