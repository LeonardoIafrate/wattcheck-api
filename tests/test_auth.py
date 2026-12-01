from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app import config, models
from tests.conftest import JOAO, MARIA, SENHA


def test_registro_cria_cliente_e_nao_devolve_senha(api):
    conta = api.registrar(JOAO)
    assert conta["cpf"] == "11144477735"
    assert conta["papel"] == "cliente"
    assert "senha" not in conta and "senha_hash" not in conta


def test_registro_nao_aceita_virar_admin(api):
    conta = api.registrar({**JOAO, "papel": "admin"})
    assert conta["papel"] == "cliente"


def test_registro_duplicado_retorna_409(api):
    api.registrar(JOAO)
    assert api.post("/auth/registro", json={**JOAO, "cpf": "52998224725"}).status_code == 409


def test_registro_com_dados_invalidos_retorna_422(api):
    invalido = {**JOAO, "cpf": "111.444.777-36", "email": "joao@", "nome": "João 1", "senha": "fraca"}
    resposta = api.post("/auth/registro", json=invalido)
    assert resposta.status_code == 422
    assert {erro["loc"][-1] for erro in resposta.json()["detail"]} == {"cpf", "email", "nome", "senha"}


def test_login_com_senha_errada_retorna_401(api):
    api.registrar(JOAO)
    resposta = api.post("/auth/login", data={"username": JOAO["email"], "password": "Errada@123"})
    assert resposta.status_code == 401


def test_rotas_protegidas_exigem_login(api):
    for metodo, url in [
        ("get", "/usuarios/me"),
        ("get", "/residencias"),
        ("get", "/convites"),
        ("get", "/eletrodomesticos/1"),
        ("get", "/admin/contas"),
    ]:
        assert getattr(api, metodo)(url).status_code == 401, url


def test_token_invalido_ou_vencido_retorna_401(api):
    conta = api.registrar(JOAO)
    vencido = jwt.encode(
        {"sub": str(conta["id"]), "exp": datetime.now(UTC) - timedelta(minutes=1)}, config.SECRET_KEY, "HS256"
    )
    assert api.get("/usuarios/me", {"Authorization": f"Bearer {vencido}"}).status_code == 401
    assert api.get("/usuarios/me", {"Authorization": "Bearer abc"}).status_code == 401


def test_minha_conta_mostra_e_altera_so_os_meus_dados(api):
    joao = api.conta(JOAO)
    api.conta(MARIA)

    assert api.get("/usuarios/me", joao).json()["email"] == JOAO["email"]
    resposta = api.patch("/usuarios/me", joao, json={"nome": "João Pedro da Silva"})
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "João Pedro da Silva"

    assert api.patch("/usuarios/me", joao, json={"email": MARIA["email"]}).status_code == 409
    assert api.patch("/usuarios/me", joao, json={"nome": None}).status_code == 422


def test_trocar_senha(api):
    joao = api.conta(JOAO)
    assert (
        api.put(
            "/usuarios/me/senha", joao, json={"senha_atual": "Errada@1", "nova_senha": "Nova@1234"}
        ).status_code
        == 400
    )
    assert (
        api.put(
            "/usuarios/me/senha", joao, json={"senha_atual": JOAO["senha"], "nova_senha": "fraca"}
        ).status_code
        == 422
    )
    assert (
        api.put(
            "/usuarios/me/senha", joao, json={"senha_atual": JOAO["senha"], "nova_senha": "Nova@1234"}
        ).status_code
        == 204
    )
    api.token(JOAO["email"], "Nova@1234")


def test_excluir_minha_conta(api):
    joao = api.conta(JOAO)
    assert api.delete("/usuarios/me", joao).status_code == 204
    assert api.get("/usuarios/me", joao).status_code == 401


def test_login_fica_fora_do_swagger_mas_continua_no_authorize(api):
    esquema = api.client.get("/openapi.json").json()
    assert "/auth/login" not in esquema["paths"]
    fluxo = esquema["components"]["securitySchemes"]["OAuth2PasswordBearer"]["flows"]["password"]
    # Relativo ao /openapi.json, para o Authorize funcionar também atrás do /api do docker
    assert fluxo["tokenUrl"] == "auth/login"


# ---------- trava depois de várias senhas erradas ----------


def _entrar(api, senha, email=JOAO["email"]):
    return api.post("/auth/login", data={"username": email, "password": senha})


def _errar(api, vezes):
    return [_entrar(api, "Errada@123").status_code for _ in range(vezes)]


def test_cinco_senhas_erradas_travam_o_login_mesmo_com_a_senha_certa(api):
    api.registrar(JOAO)
    assert _errar(api, 5) == [401] * 5
    resposta = _entrar(api, SENHA)
    assert resposta.status_code == 401  # travado responde igual a senha errada
    assert resposta.json() == {"detail": "E-mail ou senha incorretos"}


def test_login_certo_zera_a_contagem(api):
    api.registrar(JOAO)
    assert _errar(api, 4) == [401] * 4
    assert _entrar(api, SENHA).status_code == 200
    assert _errar(api, 4) == [401] * 4


def test_depois_dos_15_minutos_o_login_volta(api):
    api.registrar(JOAO)
    _errar(api, 5)
    with api.sessao() as db:
        db.get(models.TentativaLogin, JOAO["email"]).travado_ate = datetime.now() - timedelta(seconds=1)
        db.commit()
    assert _entrar(api, SENHA).status_code == 200


def test_email_sem_conta_trava_igual_para_nao_revelar_quem_tem_conta(api):
    api.registrar(JOAO)
    com_conta = [_entrar(api, "Errada@123") for _ in range(6)]
    sem_conta = [_entrar(api, "Errada@123", "ninguem@email.com") for _ in range(6)]
    assert [r.status_code for r in com_conta] == [r.status_code for r in sem_conta] == [401] * 6
    assert [r.json() for r in com_conta] == [r.json() for r in sem_conta]
    assert [dict(r.headers) for r in com_conta][0].keys() == [dict(r.headers) for r in sem_conta][0].keys()


def test_admin_desbloqueando_a_conta_libera_o_login_travado(api):
    admin = api.criar_admin_direto()
    api.registrar(JOAO)
    _errar(api, 5)
    with api.sessao() as db:
        conta_id = db.scalar(select(models.Usuario.id).where(models.Usuario.email == JOAO["email"]))
    assert api.patch(f"/admin/contas/{conta_id}", admin, json={"ativo": True}).status_code == 200
    assert _entrar(api, SENHA).status_code == 200


def test_login_travado_confere_a_senha_do_mesmo_jeito(api, monkeypatch):
    """Se o travado pulasse a conferência da senha, responderia mais rápido e entregaria a trava."""
    from app.routers import autenticacao

    api.registrar(JOAO)
    _errar(api, 5)
    conferidas = []
    original = autenticacao.verificar_senha
    monkeypatch.setattr(autenticacao, "verificar_senha", lambda *a: conferidas.append(1) or original(*a))
    assert _entrar(api, SENHA).status_code == 401
    assert conferidas == [1]
