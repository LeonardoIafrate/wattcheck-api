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
    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture()
def brevo(monkeypatch):
    """Liga o envio pela Brevo com uma chave falsa e guarda os pedidos que iriam para lá."""
    monkeypatch.setattr(config, "BREVO_API_KEY", "xkeysib-teste")
    monkeypatch.setattr(config, "EMAIL_REMETENTE", "WattCheck <eu@gmail.com>")
    pedidos = []

    def urlopen(pedido, timeout):
        pedidos.append(pedido)
        return RespostaFalsa()

    monkeypatch.setattr(envio_email.urllib.request, "urlopen", urlopen)
    return pedidos


def test_sem_chave_o_link_vai_para_o_log(monkeypatch, caplog):
    monkeypatch.setattr(config, "BREVO_API_KEY", "")
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        autenticacao.enviar_link("joao@email.com", LINK)
    assert LINK in caplog.text


def test_com_chave_envia_pela_brevo_sem_por_o_link_no_log(brevo, caplog):
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        autenticacao.enviar_link("joao@email.com", LINK)

    assert len(brevo) == 1
    pedido = brevo[0]
    assert pedido.full_url == envio_email.URL_BREVO
    assert pedido.get_header("Api-key") == "xkeysib-teste"
    corpo = json.loads(pedido.data)
    assert corpo["sender"] == {"name": "WattCheck", "email": "eu@gmail.com"}
    assert corpo["to"] == [{"email": "joao@email.com"}]
    assert LINK in corpo["textContent"] and LINK in corpo["htmlContent"]
    assert "enviado para joao@email.com" in caplog.text
    assert LINK not in caplog.text


def test_pedido_pela_api_envia_o_email_so_para_quem_tem_conta(api, brevo):
    api.registrar(JOAO)
    assert api.post("/auth/esqueci-senha", json={"email": "ninguem@email.com"}).status_code == 202
    assert brevo == []
    assert api.post("/auth/esqueci-senha", json={"email": JOAO["email"]}).status_code == 202
    assert len(brevo) == 1
    assert json.loads(brevo[0].data)["to"] == [{"email": JOAO["email"]}]


@pytest.mark.parametrize(
    "erro",
    [
        urllib.error.HTTPError(envio_email.URL_BREVO, 401, "Unauthorized", {}, io.BytesIO(b"chave")),
        urllib.error.URLError("sem rede"),
        TimeoutError("demorou"),
    ],
)
def test_falha_no_envio_so_vai_para_o_log(monkeypatch, caplog, erro):
    monkeypatch.setattr(config, "BREVO_API_KEY", "xkeysib-teste")

    def urlopen(pedido, timeout):
        raise erro

    monkeypatch.setattr(envio_email.urllib.request, "urlopen", urlopen)
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        assert envio_email.enviar("joao@email.com", "assunto", "texto", "<p>html</p>") is False
    assert "serviço de e-mail" in caplog.text
