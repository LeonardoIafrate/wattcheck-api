from datetime import date

import pytest

from app import models
from tests.conftest import CHUVEIRO, GELADEIRA, JOAO, MARIA, PEDRO

NOVEMBRO = {"mes": "2025-11", "kwh": 200, "valor_reais": 170}


@pytest.fixture()
def casa(api):
    """João é o dono, Maria é da família e a casa tem chuveiro e geladeira (5,2 kWh por dia)."""
    joao = api.conta(JOAO)
    maria = api.conta(MARIA)
    casa = api.casa(joao)
    api.eletro(joao, casa["id"], CHUVEIRO)  # 6800 W x 0,5 h = 3,4 kWh/dia
    api.eletro(joao, casa["id"], GELADEIRA)  # 75 W x 24 h = 1,8 kWh/dia
    convite = api.convidar(joao, casa["id"], MARIA["email"])
    api.post(f"/convites/{convite['id']}/aceitar", maria)
    return {"id": casa["id"], "url": f"/residencias/{casa['id']}/contas-de-luz", "joao": joao, "maria": maria}


def test_compara_a_conta_com_os_aparelhos(api, casa):
    resposta = api.post(casa["url"], casa["maria"], json=NOVEMBRO)
    assert resposta.status_code == 201
    assert resposta.json() == {
        "mes": "2025-11",
        "dias": 30,
        "kwh": 200,
        "valor_reais": 170,
        "tarifa_paga_kwh": 0.85,
        "estimado_kwh": 156.0,  # 5,2 kWh x 30 dias
        "diferenca_kwh": 44.0,
        "diferenca_pct": 22.0,
    }


def test_usa_os_dias_de_cada_mes_e_lista_do_mais_recente(api, casa):
    api.post(casa["url"], casa["joao"], json={"mes": "2024-02", "kwh": 150})  # ano bissexto
    api.post(casa["url"], casa["joao"], json=NOVEMBRO)
    contas = api.get(casa["url"], casa["maria"]).json()
    assert [c["mes"] for c in contas] == ["2025-11", "2024-02"]
    assert contas[1]["dias"] == 29 and contas[1]["estimado_kwh"] == 150.8
    assert contas[1]["tarifa_paga_kwh"] is None


def test_um_mes_por_casa(api, casa):
    api.post(casa["url"], casa["joao"], json=NOVEMBRO)
    assert api.post(casa["url"], casa["maria"], json=NOVEMBRO).status_code == 409


def test_mes_invalido_ou_no_futuro_retorna_422(api, casa):
    proximo_ano = f"{date.today().year + 1}-01"
    for mes in ["2025-13", "11/2025", proximo_ano]:
        assert api.post(casa["url"], casa["joao"], json={**NOVEMBRO, "mes": mes}).status_code == 422, mes
    assert api.post(casa["url"], casa["joao"], json={**NOVEMBRO, "kwh": 0}).status_code == 422


def test_corrige_e_exclui_um_mes(api, casa):
    api.post(casa["url"], casa["joao"], json=NOVEMBRO)
    url = f"{casa['url']}/2025-11"
    corrigida = api.patch(url, casa["maria"], json={"kwh": 156, "valor_reais": None}).json()
    assert corrigida["diferenca_kwh"] == 0 and corrigida["valor_reais"] is None
    assert api.patch(url, casa["maria"], json={"kwh": None}).status_code == 422
    assert api.delete(url, casa["maria"]).status_code == 204
    assert api.get(casa["url"], casa["joao"]).json() == []
    assert api.delete(url, casa["joao"]).status_code == 404


def test_quem_nao_e_da_familia_nao_ve(api, casa):
    api.post(casa["url"], casa["joao"], json=NOVEMBRO)
    pedro = api.conta(PEDRO)
    assert api.get(casa["url"], pedro).status_code == 404
    assert api.post(casa["url"], pedro, json={**NOVEMBRO, "mes": "2025-10"}).status_code == 404
    assert api.delete(f"{casa['url']}/2025-11", pedro).status_code == 404


def test_excluir_a_casa_apaga_as_contas(api, casa):
    api.post(casa["url"], casa["joao"], json=NOVEMBRO)
    assert api.delete(f"/residencias/{casa['id']}", casa["joao"]).status_code == 204
    with api.sessao() as db:
        assert db.query(models.ContaLuz).count() == 0
