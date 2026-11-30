import json

from app import config, models, tarifas
from tests.conftest import CASA, CHUVEIRO, JOAO

RJ = {**CASA, "uf": "RJ"}


def _tarifa(distribuidora_id: str) -> float:
    return tarifas.buscar(distribuidora_id).tarifa_kwh


# ---------- o arquivo de tarifas ----------


def test_todo_estado_tem_uma_distribuidora_principal_que_o_atende():
    for uf in tarifas.UFS:
        principal = tarifas.principal(uf)
        assert principal is not None, uf
        assert uf in principal.ufs
        assert 0.2 < principal.tarifa_kwh < 2


def test_ids_do_arquivo_nao_se_repetem():
    bruto = json.loads(tarifas.ARQUIVO.read_text(encoding="utf-8"))
    ids = [d["id"] for d in bruto["distribuidoras"]]
    assert len(ids) == len(set(ids))


# ---------- GET /tarifas ----------


def test_lista_as_distribuidoras_do_estado_com_a_principal_primeiro_sem_login(api):
    resposta = api.get("/tarifas", params={"uf": "sp"})
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["uf"] == "SP"
    assert corpo["distribuidoras"][0]["id"] == "enel-distribuicao-sao-paulo"
    assert corpo["distribuidoras"][0]["principal"] is True
    assert "cpfl-paulista" in [d["id"] for d in corpo["distribuidoras"]]
    assert sum(d["principal"] for d in corpo["distribuidoras"]) == 1


def test_uf_invalida_retorna_422(api):
    assert api.get("/tarifas", params={"uf": "XX"}).status_code == 422


# ---------- a tarifa da casa ----------


def test_casa_sem_distribuidora_usa_a_principal_do_estado(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao, RJ)
    assert casa["uf"] == "RJ"
    assert casa["distribuidora_id"] is None
    assert casa["distribuidora_nome"] == "Light"
    assert casa["tarifa_origem"] == "estado"
    assert casa["tarifa_kwh"] == _tarifa("light")


def test_casa_com_distribuidora_usa_a_tarifa_dela_no_consumo(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao, {**RJ, "distribuidora_id": "enel-distribuicao-rio"})
    assert casa["tarifa_origem"] == "distribuidora"
    api.eletro(joao, casa["id"], CHUVEIRO)

    consumo = api.get(f"/residencias/{casa['id']}/consumo", joao).json()
    assert consumo["tarifa_origem"] == "distribuidora"
    assert consumo["tarifa_kwh"] == _tarifa("enel-distribuicao-rio")
    assert consumo["custo_total_reais"] == round(102 * _tarifa("enel-distribuicao-rio"), 2)


def test_tarifa_informada_na_consulta_vence_a_da_casa(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao, RJ)
    eletro = api.eletro(joao, casa["id"], CHUVEIRO)
    corpo = api.get(f"/eletrodomesticos/{eletro['id']}/consumo", joao, params={"tarifa": 0.5}).json()
    assert corpo["tarifa_origem"] == "informada"
    assert corpo["tarifa_kwh"] == 0.5


def test_criar_casa_exige_uf_valida_e_distribuidora_do_estado(api):
    joao = api.conta(JOAO)
    sem_uf = {k: v for k, v in CASA.items() if k != "uf"}
    assert api.post("/residencias", joao, json=sem_uf).status_code == 422
    assert api.post("/residencias", joao, json={**CASA, "uf": "XX"}).status_code == 422
    assert api.post("/residencias", joao, json={**CASA, "distribuidora_id": "nao-existe"}).status_code == 422
    resposta = api.post("/residencias", joao, json={**CASA, "distribuidora_id": "light"})
    assert resposta.status_code == 422
    assert "não atende SP" in resposta.json()["detail"]


def test_mudar_de_estado_esquece_a_distribuidora_que_nao_atende_o_novo(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao, {**CASA, "distribuidora_id": "cpfl-paulista"})
    corpo = api.patch(f"/residencias/{casa['id']}", joao, json={"uf": "MG"}).json()
    assert corpo["distribuidora_id"] is None
    assert corpo["distribuidora_nome"] == "Cemig"


def test_mudar_de_estado_mantem_a_distribuidora_que_atende_os_dois(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao, {**CASA, "distribuidora_id": "cpfl-santa-cruz"})
    corpo = api.patch(f"/residencias/{casa['id']}", joao, json={"uf": "PR"}).json()
    assert corpo["distribuidora_id"] == "cpfl-santa-cruz"


def test_distribuidora_null_volta_para_a_principal(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao, {**CASA, "distribuidora_id": "cpfl-paulista"})
    corpo = api.patch(f"/residencias/{casa['id']}", joao, json={"distribuidora_id": None}).json()
    assert corpo["tarifa_origem"] == "estado"
    assert corpo["distribuidora_nome"] == "Enel Distribuição São Paulo"
    resposta = api.patch(f"/residencias/{casa['id']}", joao, json={"distribuidora_id": "light"})
    assert resposta.status_code == 422


def test_casa_antiga_sem_estado_usa_a_tarifa_do_env(api):
    joao = api.conta(JOAO)
    casa = api.casa(joao)
    with api.sessao() as db:
        db.get(models.Residencia, casa["id"]).uf = None
        db.commit()
    corpo = api.get(f"/residencias/{casa['id']}", joao).json()
    assert corpo["tarifa_origem"] == "padrao"
    assert corpo["tarifa_kwh"] == config.TARIFA_KWH
