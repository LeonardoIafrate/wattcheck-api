from app import models
from tests.conftest import CASA, CHUVEIRO, JOAO, MARIA, PEDRO


def _familia(api):
    """João é dono de uma casa e Maria aceitou o convite."""
    joao, maria = api.conta(JOAO), api.conta(MARIA)
    casa = api.casa(joao)
    convite = api.convidar(joao, casa["id"], MARIA["email"])
    assert api.post(f"/convites/{convite['id']}/aceitar", maria).status_code == 200
    return joao, maria, casa


def test_criar_e_listar_residencias(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao)
    assert casa["sou_dono"] is True
    assert api.get("/residencias", joao).json() == [casa]


def test_quem_nao_e_da_familia_nao_ve_a_casa(api):
    joao, pedro = api.conta(JOAO), api.conta(PEDRO)
    casa = api.casa(joao)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)

    assert api.get(f"/residencias/{casa['id']}", pedro).status_code == 404
    assert api.get(f"/residencias/{casa['id']}/eletrodomesticos", pedro).status_code == 404
    assert api.get(f"/residencias/{casa['id']}/consumo", pedro).status_code == 404
    assert api.get(f"/eletrodomesticos/{eletro['id']}", pedro).status_code == 404
    assert api.delete(f"/eletrodomesticos/{eletro['id']}", pedro).status_code == 404
    assert api.post(f"/residencias/{casa['id']}/eletrodomesticos", pedro, json=CHUVEIRO).status_code == 404


def test_convite_aceito_da_acesso_a_casa(api):
    joao, maria, casa = _familia(api)

    residencias = api.get("/residencias", maria).json()
    assert residencias == [{**casa, "sou_dono": False}]

    membros = api.get(f"/residencias/{casa['id']}/membros", maria).json()
    assert [(m["nome"], m["dono"]) for m in membros] == [("João da Silva", True), ("Maria da Silva", False)]
    assert set(membros[0]) == {"usuario_id", "nome", "dono"}


def test_membro_cadastra_e_edita_aparelhos(api):
    joao, maria, casa = _familia(api)
    eletro = api.eletro(maria, casa["id"], CHUVEIRO)

    assert api.patch(f"/eletrodomesticos/{eletro['id']}", maria, json={"potencia_w": 5500}).status_code == 200
    assert api.get(f"/eletrodomesticos/{eletro['id']}", joao).json()["potencia_w"] == 5500


def test_membro_nao_altera_a_casa_nem_convida(api):
    joao, maria, casa = _familia(api)
    assert api.patch(f"/residencias/{casa['id']}", maria, json={"nome": "Minha"}).status_code == 403
    assert api.delete(f"/residencias/{casa['id']}", maria).status_code == 403
    assert (
        api.post(f"/residencias/{casa['id']}/convites", maria, json={"email": PEDRO["email"]}).status_code
        == 403
    )


def test_membro_nao_ve_os_dados_pessoais_do_dono(api):
    joao, maria, casa = _familia(api)
    texto = str(api.get(f"/residencias/{casa['id']}/membros", maria).json()) + str(
        api.get(f"/residencias/{casa['id']}", maria).json()
    )
    for dado in ["11144477735", JOAO["email"], JOAO["data_nascimento"]]:
        assert dado not in texto


def test_convite_recusado_nao_da_acesso(api):
    joao, pedro = api.conta(JOAO), api.conta(PEDRO)
    casa = api.casa(joao)
    convite = api.convidar(joao, casa["id"], PEDRO["email"])

    assert [c["id"] for c in api.get("/convites", pedro).json()] == [convite["id"]]
    assert api.post(f"/convites/{convite['id']}/recusar", pedro).json()["status"] == "recusado"
    assert api.get(f"/residencias/{casa['id']}", pedro).status_code == 404
    assert api.post(f"/convites/{convite['id']}/aceitar", pedro).status_code == 409
    assert api.get("/convites", pedro).json() == []


def test_so_o_convidado_responde_o_convite(api):
    joao, maria = api.conta(JOAO), api.conta(MARIA)
    api.conta(PEDRO)
    casa = api.casa(joao)
    convite = api.convidar(joao, casa["id"], PEDRO["email"])

    assert api.post(f"/convites/{convite['id']}/aceitar", maria).status_code == 404
    assert api.post(f"/convites/{convite['id']}/aceitar", joao).status_code == 404


def test_regras_do_convite(api):
    joao, maria, casa = _familia(api)
    api.conta(PEDRO)

    # Quem já é da família não recebe convite de novo.
    assert (
        api.post(f"/residencias/{casa['id']}/convites", joao, json={"email": MARIA["email"]}).status_code
        == 409
    )
    # E-mail sem conta.
    assert (
        api.post(f"/residencias/{casa['id']}/convites", joao, json={"email": "x@email.com"}).status_code
        == 404
    )
    # Um convite pendente por pessoa.
    api.convidar(joao, casa["id"], PEDRO["email"])
    assert (
        api.post(f"/residencias/{casa['id']}/convites", joao, json={"email": PEDRO["email"]}).status_code
        == 409
    )


def test_dono_cancela_convite(api):
    joao, pedro = api.conta(JOAO), api.conta(PEDRO)
    casa = api.casa(joao)
    convite = api.convidar(joao, casa["id"], PEDRO["email"])

    assert api.delete(f"/convites/{convite['id']}", pedro).status_code == 404
    assert api.delete(f"/convites/{convite['id']}", joao).status_code == 204
    assert api.post(f"/convites/{convite['id']}/aceitar", pedro).status_code == 409
    assert [c["status"] for c in api.get(f"/residencias/{casa['id']}/convites", joao).json()] == ["cancelado"]


def test_membro_sai_da_familia(api):
    joao, maria, casa = _familia(api)
    maria_id = api.get("/usuarios/me", maria).json()["id"]

    assert api.delete(f"/residencias/{casa['id']}/membros/{maria_id}", maria).status_code == 204
    assert api.get(f"/residencias/{casa['id']}", maria).status_code == 404


def test_dono_remove_membro_mas_membro_nao_remove_ninguem(api):
    joao, maria, casa = _familia(api)
    pedro = api.conta(PEDRO)
    convite = api.convidar(joao, casa["id"], PEDRO["email"])
    api.post(f"/convites/{convite['id']}/aceitar", pedro)
    ids = {m["nome"]: m["usuario_id"] for m in api.get(f"/residencias/{casa['id']}/membros", joao).json()}

    assert api.delete(f"/residencias/{casa['id']}/membros/{ids['Pedro Souza']}", maria).status_code == 403
    assert api.delete(f"/residencias/{casa['id']}/membros/{ids['João da Silva']}", maria).status_code == 403
    assert api.delete(f"/residencias/{casa['id']}/membros/{ids['Pedro Souza']}", joao).status_code == 204
    assert api.get(f"/residencias/{casa['id']}", pedro).status_code == 404


def test_dono_nao_sai_da_propria_casa(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao)
    joao_id = api.get("/usuarios/me", joao).json()["id"]
    assert api.delete(f"/residencias/{casa['id']}/membros/{joao_id}", joao).status_code == 409


def test_pessoa_pode_estar_em_mais_de_uma_familia(api):
    joao, maria, casa = _familia(api)
    pedro = api.conta(PEDRO)
    casa_pedro = api.casa(pedro, {**CASA, "nome": "Casa do Pedro"})
    convite = api.convidar(pedro, casa_pedro["id"], MARIA["email"])
    api.post(f"/convites/{convite['id']}/aceitar", maria)

    assert {r["nome"] for r in api.get("/residencias", maria).json()} == {"Casa", "Casa do Pedro"}


def test_excluir_a_casa_apaga_aparelhos_e_tira_os_membros(api):
    joao, maria, casa = _familia(api)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)

    assert api.delete(f"/residencias/{casa['id']}", joao).status_code == 204
    assert api.get("/residencias", maria).json() == []
    assert api.get(f"/eletrodomesticos/{eletro['id']}", joao).status_code == 404


def test_excluir_a_conta_do_dono_passa_a_casa_para_o_membro_mais_antigo(api):
    joao, maria, casa = _familia(api)
    pedro = api.conta(PEDRO)
    convite = api.convidar(joao, casa["id"], PEDRO["email"])
    api.post(f"/convites/{convite['id']}/aceitar", pedro)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)

    assert api.delete("/usuarios/me", joao).status_code == 204

    assert api.get(f"/residencias/{casa['id']}", maria).json()["sou_dono"] is True
    assert api.get(f"/residencias/{casa['id']}", pedro).json()["sou_dono"] is False
    assert api.get(f"/eletrodomesticos/{eletro['id']}", maria).status_code == 200
    membros = api.get(f"/residencias/{casa['id']}/membros", pedro).json()
    assert [(m["nome"], m["dono"]) for m in membros] == [("Maria da Silva", True), ("Pedro Souza", False)]


def test_excluir_a_conta_do_dono_sem_familia_apaga_a_casa(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)
    assert api.delete("/usuarios/me", joao).status_code == 204

    maria = api.conta(MARIA)
    assert api.get("/residencias", maria).json() == []
    with api.sessao() as db:
        assert db.get(models.Residencia, casa["id"]) is None
        assert db.get(models.Eletrodomestico, eletro["id"]) is None


def test_dono_passa_a_casa_para_um_membro(api):
    joao, maria, casa = _familia(api)
    maria_id = api.get("/usuarios/me", maria).json()["id"]

    resposta = api.put(f"/residencias/{casa['id']}/dono", joao, json={"usuario_id": maria_id})
    assert resposta.status_code == 200
    assert resposta.json()["sou_dono"] is False

    assert api.get(f"/residencias/{casa['id']}", maria).json()["sou_dono"] is True
    assert api.patch(f"/residencias/{casa['id']}", joao, json={"nome": "Outra"}).status_code == 403
    joao_id = api.get("/usuarios/me", joao).json()["id"]
    assert api.delete(f"/residencias/{casa['id']}/membros/{joao_id}", joao).status_code == 204


def test_regras_para_passar_a_casa(api):
    joao, maria, casa = _familia(api)
    pedro = api.conta(PEDRO)
    contas = [api.get("/usuarios/me", h).json() for h in (joao, maria, pedro)]
    ids = {c["nome"]: c["id"] for c in contas}
    rota = f"/residencias/{casa['id']}/dono"

    assert api.put(rota, maria, json={"usuario_id": ids["Maria da Silva"]}).status_code == 403
    assert api.put(rota, pedro, json={"usuario_id": ids["Pedro Souza"]}).status_code == 404
    assert api.put(rota, joao, json={"usuario_id": ids["João da Silva"]}).status_code == 409
    assert api.put(rota, joao, json={"usuario_id": ids["Pedro Souza"]}).status_code == 404
