import logging
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app import config, models
from app.routers import autenticacao
from tests.conftest import JOAO, SENHA

NOVA = "NovaSenha@456"


@pytest.fixture()
def links(monkeypatch):
    """Guarda os links que seriam enviados por e-mail."""
    enviados = []
    monkeypatch.setattr(autenticacao, "enviar_link", lambda email, link: enviados.append((email, link)))
    return enviados


def _codigo(link: str) -> str:
    return link.split("codigo=")[1]


def _pedir(api, email=JOAO["email"]):
    resposta = api.post("/auth/esqueci-senha", json={"email": email})
    assert resposta.status_code == 202
    return resposta.json()["mensagem"]


def _redefinir(api, codigo, senha=NOVA):
    return api.post("/auth/redefinir-senha", json={"codigo": codigo, "nova_senha": senha})


def _login(api, senha):
    return api.post("/auth/login", data={"username": JOAO["email"], "password": senha})


def test_resposta_igual_com_ou_sem_conta(api, links):
    api.registrar(JOAO)
    assert _pedir(api, " JOAO@email.com ") == _pedir(api, "ninguem@email.com")
    assert len(links) == 1
    email, link = links[0]
    assert email == JOAO["email"]
    assert link.startswith(f"{config.FRONT_URL}/redefinir-senha?codigo=")


def test_redefine_a_senha_e_o_link_vale_uma_vez(api, links):
    api.registrar(JOAO)
    _pedir(api)
    codigo = _codigo(links[0][1])

    assert _redefinir(api, codigo).status_code == 204
    assert _login(api, SENHA).status_code == 401
    assert _login(api, NOVA).status_code == 200
    assert _redefinir(api, codigo, "Outra@789").status_code == 400


def test_banco_guarda_so_o_hash_do_codigo(api, links):
    api.registrar(JOAO)
    _pedir(api)
    codigo = _codigo(links[0][1])
    with api.sessao() as db:
        pedido = db.scalar(select(models.RedefinicaoSenha))
        assert pedido.codigo_hash != codigo and len(pedido.codigo_hash) == 64


def test_pedir_de_novo_invalida_o_link_anterior(api, links):
    api.registrar(JOAO)
    _pedir(api)
    _pedir(api)
    primeiro, segundo = (_codigo(link) for _, link in links)
    assert _redefinir(api, primeiro).status_code == 400
    assert _redefinir(api, segundo).status_code == 204


def test_link_vencido_ou_inventado_retorna_400(api, links):
    api.registrar(JOAO)
    _pedir(api)
    with api.sessao() as db:
        db.scalar(select(models.RedefinicaoSenha)).expira_em = datetime.now() - timedelta(minutes=1)
        db.commit()
    assert _redefinir(api, _codigo(links[0][1])).status_code == 400
    assert _redefinir(api, "x" * 43).status_code == 400


def test_senha_nova_fraca_retorna_422(api, links):
    api.registrar(JOAO)
    _pedir(api)
    assert _redefinir(api, _codigo(links[0][1]), "fraca").status_code == 422


def test_conta_bloqueada_nao_recebe_link(api, links):
    api.registrar(JOAO)
    with api.sessao() as db:
        db.scalar(select(models.Usuario)).ativo = False
        db.commit()
    _pedir(api)
    assert links == []


def test_redefinir_destrava_o_login(api, links):
    api.registrar(JOAO)
    for _ in range(config.LOGIN_MAX_TENTATIVAS):
        _login(api, "Errada@123")
    assert _login(api, SENHA).status_code == 401  # travado
    _pedir(api)
    _redefinir(api, _codigo(links[0][1]))
    assert _login(api, NOVA).status_code == 200


def test_link_aparece_no_terminal(caplog):
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        autenticacao.enviar_link("joao@email.com", "http://front/redefinir-senha?codigo=abc")
    assert "http://front/redefinir-senha?codigo=abc" in caplog.text
