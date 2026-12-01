from datetime import date

from app import models
from tests.conftest import JOAO, MARIA


def test_cliente_nao_acessa_a_administracao(api):
    joao = api.conta(JOAO)
    assert api.get("/admin/contas", joao).status_code == 403
    assert api.post("/admin/admins", joao, json=MARIA).status_code == 403


def test_so_admin_cria_admin(api):
    admin = api.criar_admin_direto()
    resposta = api.post("/admin/admins", admin, json=MARIA)
    assert resposta.status_code == 201
    assert resposta.json()["papel"] == "admin"

    maria = api.token(MARIA["email"])
    assert api.get("/admin/contas", maria).status_code == 200


def test_admin_ve_so_o_resumo_das_contas(api):
    admin = api.criar_admin_direto()
    joao = api.conta(JOAO)
    casa = api.casa(joao)

    contas = api.get("/admin/contas", admin).json()["contas"]
    assert set(contas[0]) == {"id", "nome", "email", "papel", "ativo"}

    # E não entra na casa de ninguém.
    assert api.get(f"/residencias/{casa['id']}", admin).status_code == 404


def test_admin_bloqueia_e_desbloqueia_conta(api):
    admin = api.criar_admin_direto()
    joao = api.conta(JOAO)
    joao_id = api.get("/usuarios/me", joao).json()["id"]

    assert api.patch(f"/admin/contas/{joao_id}", admin, json={"ativo": False}).json()["ativo"] is False
    assert api.get("/usuarios/me", joao).status_code == 401
    assert (
        api.post("/auth/login", data={"username": JOAO["email"], "password": JOAO["senha"]}).status_code
        == 403
    )

    api.patch(f"/admin/contas/{joao_id}", admin, json={"ativo": True})
    assert api.get("/usuarios/me", api.token(JOAO["email"])).status_code == 200


def test_admin_exclui_conta(api):
    admin = api.criar_admin_direto()
    api.registrar(JOAO)
    joao_id = [c for c in api.get("/admin/contas", admin).json()["contas"] if c["email"] == JOAO["email"]][0][
        "id"
    ]
    assert api.delete(f"/admin/contas/{joao_id}", admin).status_code == 204
    assert api.delete(f"/admin/contas/{joao_id}", admin).status_code == 404


def test_nao_da_para_ficar_sem_admin(api):
    admin = api.criar_admin_direto()
    admin_id = api.get("/usuarios/me", admin).json()["id"]
    assert api.patch(f"/admin/contas/{admin_id}", admin, json={"ativo": False}).status_code == 409
    assert api.delete(f"/admin/contas/{admin_id}", admin).status_code == 409
    assert api.delete("/usuarios/me", admin).status_code == 409


def test_admin_exclui_dono_e_a_casa_passa_para_a_familia(api):
    admin = api.criar_admin_direto()
    joao, maria = api.conta(JOAO), api.conta(MARIA)
    casa = api.casa(joao)
    convite = api.convidar(joao, casa["id"], MARIA["email"])
    api.post(f"/convites/{convite['id']}/aceitar", maria)
    joao_id = api.get("/usuarios/me", joao).json()["id"]

    assert api.delete(f"/admin/contas/{joao_id}", admin).status_code == 204
    assert api.get(f"/residencias/{casa['id']}", maria).json()["sou_dono"] is True


# ---------- busca e páginas ----------


def _contas_de_teste(api, nomes):
    """Cria contas direto no banco (sem passar pela validação de CPF do registro)."""
    with api.sessao() as db:
        for n, nome in enumerate(nomes):
            db.add(
                models.Usuario(
                    cpf=f"{n:011d}",
                    email=f"{nome.split()[0].lower()}{n}@email.com",
                    nome=nome,
                    data_nascimento=date(1990, 1, 1),
                    senha_hash="x",
                )
            )
        db.commit()


def test_lista_em_paginas_com_o_total(api):
    admin = api.criar_admin_direto()
    _contas_de_teste(api, [f"Pessoa {n}" for n in range(24)])  # 25 contas com o admin

    primeira = api.get("/admin/contas", admin, params={"limit": 10}).json()
    assert (primeira["total"], primeira["limit"], primeira["offset"]) == (25, 10, 0)
    assert len(primeira["contas"]) == 10

    ultima = api.get("/admin/contas", admin, params={"limit": 10, "offset": 20}).json()
    assert len(ultima["contas"]) == 5
    ids = [c["id"] for c in primeira["contas"] + ultima["contas"]]
    assert ids == sorted(ids) and len(set(ids)) == 15


def test_busca_por_parte_do_nome_ou_do_email_sem_ligar_para_maiusculas(api):
    admin = api.criar_admin_direto()
    _contas_de_teste(api, ["Carla Souza", "Carlos Lima", "Bruna Costa"])

    por_nome = api.get("/admin/contas", admin, params={"busca": "CARL"}).json()
    assert por_nome["total"] == 2
    assert {c["nome"] for c in por_nome["contas"]} == {"Carla Souza", "Carlos Lima"}

    por_email = api.get("/admin/contas", admin, params={"busca": "bruna2@"}).json()
    assert [c["nome"] for c in por_email["contas"]] == ["Bruna Costa"]


def test_limites_da_pagina_sao_validados(api):
    admin = api.criar_admin_direto()
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        assert api.get("/admin/contas", admin, params=params).status_code == 422
