from app import config, tarifas
from tests.conftest import CHUVEIRO, GELADEIRA, JOAO

# a casa de teste fica em SP e não escolhe distribuidora: usa a principal do estado
TARIFA_SP = tarifas.principal("SP").tarifa_kwh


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
    assert corpo["tarifa_kwh"] == TARIFA_SP
    assert corpo["custo_reais"] == round(6800 * (40 / 60) / 1000 * TARIFA_SP, 2)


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
    esperado = round(round(102.0 * TARIFA_SP, 2) + round(54.0 * TARIFA_SP, 2), 2)
    assert corpo["custo_total_reais"] == esperado
    assert corpo["sem_horas_de_uso"] == [tv["id"]]


def test_estimar_potencia_pelo_consumo_mensal(api):
    corpo = api.get("/calculos/potencia", params={"consumo_kwh_mes": 54, "horas_por_dia": 24}).json()
    assert corpo["potencia_w"] == 75.0


# ---------- busca e ordenação da lista ----------

MAQUINA = {
    "nome": "Máquina de lavar",
    "marca": "Electrolux",
    "modelo": "LES09",
    "eficiencia": "A+++",
    "potencia_w": 500,
    "horas_uso_dia": 1,
}
FERRO = {  # sem horas de uso
    "nome": "Ferro de passar",
    "marca": "Philips",
    "modelo": "GC1905",
    "eficiencia": "B",
    "potencia_w": 1200,
}


def _casa_com_quatro(api):
    joao, casa = _casa(api)
    for aparelho in (CHUVEIRO, GELADEIRA, MAQUINA, FERRO):
        api.eletro(joao, casa["id"], aparelho)
    return joao, casa


def _nomes(api, joao, casa, **params):
    resposta = api.get(f"/residencias/{casa['id']}/eletrodomesticos", joao, params=params)
    assert resposta.status_code == 200
    return [e["nome"] for e in resposta.json()]


def test_busca_por_nome_marca_ou_modelo_sem_ligar_para_acento(api):
    joao, casa = _casa_com_quatro(api)
    assert _nomes(api, joao, casa, busca="maquina") == ["Máquina de lavar"]
    assert _nomes(api, joao, casa, busca="BRASTEMP") == ["Geladeira"]
    assert _nomes(api, joao, casa, busca="gc19") == ["Ferro de passar"]
    assert _nomes(api, joao, casa, busca="micro-ondas") == []


def test_ordena_por_consumo_do_maior_para_o_menor_e_sem_horas_no_fim(api):
    joao, casa = _casa_com_quatro(api)
    esperado = ["Chuveiro elétrico", "Geladeira", "Máquina de lavar", "Ferro de passar"]
    assert _nomes(api, joao, casa, ordem="consumo") == esperado
    assert _nomes(api, joao, casa, ordem="consumo", direcao="asc") == [
        "Máquina de lavar",
        "Geladeira",
        "Chuveiro elétrico",
        "Ferro de passar",
    ]


def test_ordena_por_uso(api):
    joao, casa = _casa_com_quatro(api)
    assert _nomes(api, joao, casa, ordem="uso") == [
        "Geladeira",
        "Máquina de lavar",
        "Chuveiro elétrico",
        "Ferro de passar",
    ]


def test_ordena_por_selo_nos_dois_sentidos(api):
    joao, casa = _casa_com_quatro(api)
    assert _nomes(api, joao, casa, ordem="selo") == [
        "Máquina de lavar",
        "Geladeira",
        "Ferro de passar",
        "Chuveiro elétrico",
    ]
    assert _nomes(api, joao, casa, ordem="selo", direcao="desc") == [
        "Chuveiro elétrico",
        "Ferro de passar",
        "Geladeira",
        "Máquina de lavar",
    ]


def test_ordena_por_nome_e_busca_junto(api):
    joao, casa = _casa_com_quatro(api)
    assert _nomes(api, joao, casa, ordem="nome") == [
        "Chuveiro elétrico",
        "Ferro de passar",
        "Geladeira",
        "Máquina de lavar",
    ]
    assert _nomes(api, joao, casa, busca="e", ordem="nome", direcao="desc")[0] == "Máquina de lavar"


def test_ordem_invalida_retorna_422(api):
    joao, casa = _casa(api)
    url = f"/residencias/{casa['id']}/eletrodomesticos"
    assert api.get(url, joao, params={"ordem": "preco"}).status_code == 422
    assert api.get(url, joao, params={"direcao": "cima"}).status_code == 422


def test_consumo_da_casa_ordena_e_busca_sem_mudar_o_total(api):
    joao, casa = _casa_com_quatro(api)
    url = f"/residencias/{casa['id']}/consumo"
    padrao = api.get(url, joao).json()
    assert [a["nome"] for a in padrao["aparelhos"]] == ["Chuveiro elétrico", "Geladeira", "Máquina de lavar"]
    assert padrao["aparelhos"][0]["eficiencia"] == "E"
    assert padrao["aparelhos"][0]["marca"] == "Lorenzetti"

    por_selo = api.get(url, joao, params={"ordem": "selo"}).json()
    assert [a["eficiencia"] for a in por_selo["aparelhos"]] == ["A+++", "A", "E"]

    filtrado = api.get(url, joao, params={"busca": "geladeira"}).json()
    assert [a["nome"] for a in filtrado["aparelhos"]] == ["Geladeira"]
    assert filtrado["custo_total_reais"] == padrao["custo_total_reais"]
    assert filtrado["sem_horas_de_uso"] == padrao["sem_horas_de_uso"] != []


# ---------- bandeira tarifária ----------


def test_sem_bandeira_usa_a_verde_e_nao_muda_o_custo(api):
    joao, casa = _casa(api)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)
    corpo = api.get(f"/eletrodomesticos/{eletro['id']}/consumo", joao, params={"dias": 30}).json()
    assert corpo["bandeira"] == "verde"
    assert corpo["adicional_bandeira_kwh"] == 0
    assert corpo["custo_reais"] == round(102 * TARIFA_SP, 2)


def test_bandeira_vermelha_soma_o_adicional_no_custo_do_aparelho(api):
    joao, casa = _casa(api)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)
    params = {"dias": 30, "tarifa": 0.80, "bandeira": "vermelha2"}
    corpo = api.get(f"/eletrodomesticos/{eletro['id']}/consumo", joao, params=params).json()
    assert corpo["tarifa_kwh"] == 0.80
    assert corpo["adicional_bandeira_kwh"] == config.BANDEIRAS["vermelha2"]
    assert corpo["custo_reais"] == round(102 * (0.80 + 0.07877), 2)


def test_consumo_da_casa_separa_quanto_vem_da_bandeira(api):
    joao, casa = _casa(api)
    api.eletro(joao, casa["id"], CHUVEIRO)
    api.eletro(joao, casa["id"], GELADEIRA)
    url = f"/residencias/{casa['id']}/consumo"
    verde = api.get(url, joao, params={"tarifa": 0.80}).json()
    amarela = api.get(url, joao, params={"tarifa": 0.80, "bandeira": "amarela"}).json()

    assert verde["custo_bandeira_reais"] == 0
    assert amarela["consumo_total_kwh"] == verde["consumo_total_kwh"] == 156.0
    assert amarela["custo_bandeira_reais"] == round(156 * 0.01885, 2)
    assert amarela["custo_total_reais"] == round(156 * (0.80 + 0.01885), 2)


def test_bandeira_invalida_retorna_422(api):
    joao, casa = _casa(api)
    url = f"/residencias/{casa['id']}/consumo"
    assert api.get(url, joao, params={"bandeira": "roxa"}).status_code == 422


def test_nome_longo_demais_diz_o_limite(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao)
    url = f"/residencias/{casa['id']}/eletrodomesticos"
    resposta = api.post(url, joao, json={**CHUVEIRO, "modelo": "X" * 61})
    assert resposta.status_code == 422
    assert "no máximo 60 caracteres (você usou 61)" in resposta.json()["detail"][0]["msg"]
