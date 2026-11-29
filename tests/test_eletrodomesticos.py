from app import config
from tests.conftest import CHUVEIRO, GELADEIRA, JOAO


def _casa(api):
    joao = api.conta(JOAO)
    return joao, api.casa(joao)


def test_cadastra_lista_e_altera(api):
    joao, casa = _casa(api)
    chuveiro = api.eletro(joao, casa["id"], CHUVEIRO)
    api.eletro(joao, casa["id"], GELADEIRA)

    lista = api.get(f"/residencias/{casa['id']}/eletrodomesticos", joao).json()
    assert [e["modelo"] for e in lista] == ["Acqua Ultra", "BRM44HK"]

    resposta = api.patch(
        f"/eletrodomesticos/{chuveiro['id']}", joao, json={"potencia_w": 5500, "horas_uso_dia": None}
    )
    assert resposta.status_code == 200
    assert resposta.json()["potencia_w"] == 5500
    assert resposta.json()["horas_uso_dia"] is None


def test_mesmo_modelo_duas_vezes_na_casa_retorna_409(api):
    joao, casa = _casa(api)
    api.eletro(joao, casa["id"], CHUVEIRO)
    assert api.post(f"/residencias/{casa['id']}/eletrodomesticos", joao, json=CHUVEIRO).status_code == 409


def test_dados_invalidos_retornam_422(api):
    joao, casa = _casa(api)
    invalido = {**CHUVEIRO, "eficiencia": "Z", "potencia_w": 0}
    assert api.post(f"/residencias/{casa['id']}/eletrodomesticos", joao, json=invalido).status_code == 422
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)
    assert api.patch(f"/eletrodomesticos/{eletro['id']}", joao, json={"nome": None}).status_code == 422


def test_exclui(api):
    joao, casa = _casa(api)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)
    assert api.delete(f"/eletrodomesticos/{eletro['id']}", joao).status_code == 204
    assert api.get(f"/eletrodomesticos/{eletro['id']}", joao).status_code == 404


def test_consumo_diario_informando_horas_e_minutos(api):
    joao, casa = _casa(api)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)

    corpo = api.get(
        f"/eletrodomesticos/{eletro['id']}/consumo", joao, params={"horas": 0, "minutos": 40}
    ).json()
    assert corpo["consumo_kwh"] == 4.53
    assert corpo["tarifa_kwh"] == config.TARIFA_KWH
    assert corpo["custo_reais"] == round(6800 * (40 / 60) / 1000 * config.TARIFA_KWH, 2)


def test_consumo_mensal_usa_horas_cadastradas_e_tarifa_informada(api):
    joao, casa = _casa(api)
    eletro = api.eletro(joao, casa["id"], GELADEIRA)

    corpo = api.get(
        f"/eletrodomesticos/{eletro['id']}/consumo", joao, params={"dias": 30, "tarifa": 0.80}
    ).json()
    assert corpo["horas_por_dia"] == 24
    assert corpo["consumo_kwh"] == 54.0
    assert corpo["custo_reais"] == 43.2


def test_consumo_sem_horas_ou_com_minutos_invalidos_retorna_422(api):
    joao, casa = _casa(api)
    sem_horas = api.eletro(joao, casa["id"], {**CHUVEIRO, "horas_uso_dia": None})
    assert api.get(f"/eletrodomesticos/{sem_horas['id']}/consumo", joao).status_code == 422
    params = {"horas": 24, "minutos": 30}
    assert api.get(f"/eletrodomesticos/{sem_horas['id']}/consumo", joao, params=params).status_code == 422


def test_consumo_da_casa_ordena_do_mais_caro_e_avisa_quem_ficou_de_fora(api):
    joao, casa = _casa(api)
    api.eletro(joao, casa["id"], GELADEIRA)
    chuveiro = api.eletro(joao, casa["id"], CHUVEIRO)
    tv = api.eletro(
        joao,
        casa["id"],
        {**CHUVEIRO, "nome": "TV", "modelo": "X55", "potencia_w": 120, "horas_uso_dia": None},
    )

    corpo = api.get(f"/residencias/{casa['id']}/consumo", joao, params={"dias": 30}).json()

    assert corpo["aparelhos"][0]["eletrodomestico_id"] == chuveiro["id"]
    assert corpo["consumo_total_kwh"] == 102.0 + 54.0
    esperado = round(round(102.0 * config.TARIFA_KWH, 2) + round(54.0 * config.TARIFA_KWH, 2), 2)
    assert corpo["custo_total_reais"] == esperado
    assert corpo["sem_horas_de_uso"] == [tv["id"]]


def test_estimar_potencia_pelo_consumo_mensal(api):
    corpo = api.get("/calculos/potencia", params={"consumo_kwh_mes": 54, "horas_por_dia": 24}).json()
    assert corpo["potencia_w"] == 75.0
