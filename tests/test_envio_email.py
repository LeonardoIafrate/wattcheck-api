import io
import json
import logging
import urllib.error

import pytest

from app import config, envio_email
from app.routers import autenticacao
from tests.conftest import JOAO

LINK = "http://localhost:5173/redefinir-senha?codigo=abc"


class RespostaFalsa:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture()
def resend(monkeypatch):
    """Liga o envio com uma chave falsa e guarda os pedidos que iriam para a Resend."""
    monkeypatch.setattr(config, "BREVO_API_KEY", "")
    monkeypatch.setattr(config, "RESEND_API_KEY", "re_teste")
    pedidos = []

    def urlopen(pedido, timeout):
        pedidos.append(pedido)
        return RespostaFalsa()

    monkeypatch.setattr(envio_email.urllib.request, "urlopen", urlopen)
    return pedidos


@pytest.fixture()
def brevo(monkeypatch):
    """Liga o envio pela Brevo com uma chave falsa e guarda os pedidos."""
    monkeypatch.setattr(config, "BREVO_API_KEY", "xkeysib-teste")
    monkeypatch.setattr(config, "RESEND_API_KEY", "re_teste")
    monkeypatch.setattr(config, "EMAIL_REMETENTE", "WattCheck <eu@gmail.com>")
    pedidos = []

    def urlopen(pedido, timeout):
        pedidos.append(pedido)
        return RespostaFalsa()

    monkeypatch.setattr(envio_email.urllib.request, "urlopen", urlopen)
    return pedidos


def test_sem_chave_o_link_vai_para_o_log(monkeypatch, caplog):
    monkeypatch.setattr(config, "BREVO_API_KEY", "")
    monkeypatch.setattr(config, "RESEND_API_KEY", "")
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        autenticacao.enviar_link("joao@email.com", LINK)
    assert LINK in caplog.text


def test_com_chave_envia_pela_resend_sem_por_o_link_no_log(resend, caplog):
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        autenticacao.enviar_link("joao@email.com", LINK)

    assert len(resend) == 1
    pedido = resend[0]
    assert pedido.full_url == envio_email.URL_RESEND
    assert pedido.get_header("Authorization") == "Bearer re_teste"
    corpo = json.loads(pedido.data)
    assert corpo["to"] == ["joao@email.com"]
    assert corpo["from"] == config.EMAIL_REMETENTE
    assert LINK in corpo["text"] and LINK in corpo["html"]
    assert "enviado para joao@email.com" in caplog.text
    assert LINK not in caplog.text


def test_pedido_pela_api_envia_o_email_so_para_quem_tem_conta(api, resend):
    api.registrar(JOAO)
    assert api.post("/auth/esqueci-senha", json={"email": "ninguem@email.com"}).status_code == 202
    assert resend == []
    assert api.post("/auth/esqueci-senha", json={"email": JOAO["email"]}).status_code == 202
    assert len(resend) == 1
    assert json.loads(resend[0].data)["to"] == [JOAO["email"]]


def test_com_chave_da_brevo_usa_a_brevo(brevo):
    autenticacao.enviar_link("joao@email.com", LINK)

    assert len(brevo) == 1
    pedido = brevo[0]
    assert pedido.full_url == envio_email.URL_BREVO
    assert pedido.get_header("Api-key") == "xkeysib-teste"
    corpo = json.loads(pedido.data)
    assert corpo["sender"] == {"name": "WattCheck", "email": "eu@gmail.com"}
    assert corpo["to"] == [{"email": "joao@email.com"}]
    assert LINK in corpo["textContent"] and LINK in corpo["htmlContent"]


@pytest.mark.parametrize(
    "erro",
    [
        urllib.error.HTTPError(envio_email.URL_RESEND, 403, "Forbidden", {}, io.BytesIO(b"dominio")),
        urllib.error.URLError("sem rede"),
        TimeoutError("demorou"),
    ],
)
def test_falha_no_envio_so_vai_para_o_log(monkeypatch, caplog, erro):
    monkeypatch.setattr(config, "RESEND_API_KEY", "re_teste")

    def urlopen(pedido, timeout):
        raise erro

    monkeypatch.setattr(envio_email.urllib.request, "urlopen", urlopen)
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        assert envio_email.enviar("joao@email.com", "assunto", "texto", "<p>html</p>") is False
    assert "serviço de e-mail" in caplog.text
