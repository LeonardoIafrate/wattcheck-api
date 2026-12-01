import pytest

from app.config import CHAVE_EXEMPLO, conferir_chave

FRONT = "http://localhost:5173"


@pytest.mark.parametrize("chave", [CHAVE_EXEMPLO, "curta-demais"])
def test_producao_recusa_chave_de_exemplo_ou_curta(chave):
    with pytest.raises(ValueError, match="SECRET_KEY"):
        conferir_chave("producao", chave)


def test_producao_aceita_chave_propria():
    conferir_chave("producao", "x" * 64)


def test_desenvolvimento_aceita_a_chave_de_exemplo():
    conferir_chave("desenvolvimento", CHAVE_EXEMPLO)


def test_cors_libera_o_front(api):
    r = api.client.options(
        "/auth/login",
        headers={
            "Origin": FRONT,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == FRONT


def test_cors_nao_libera_outro_site(api):
    r = api.client.get("/", headers={"Origin": "https://site-estranho.example"})
    assert "access-control-allow-origin" not in r.headers
