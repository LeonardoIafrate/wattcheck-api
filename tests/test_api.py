from app import config
from tests.conftest import CHUVEIRO, CLIENTE, GELADEIRA


def _cadastra_cliente(client, **extra):
    resposta = client.post("/clientes", json={**CLIENTE, **extra})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _cadastra_eletro(client, dados, cpf="11144477735"):
    resposta = client.post(f"/clientes/{cpf}/eletrodomesticos", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# ---------- Clientes ----------


def test_cadastra_e_busca_cliente_com_cpf_formatado_ou_nao(client):
    criado = _cadastra_cliente(client)
    assert criado["cpf"] == "11144477735"

    assert client.get("/clientes/111.444.777-35").json() == criado
    assert client.get("/clientes/11144477735").json() == criado


def test_cliente_duplicado_retorna_409(client):
    _cadastra_cliente(client)
    resposta = client.post("/clientes", json=CLIENTE)
    assert resposta.status_code == 409


def test_cliente_com_dados_invalidos_retorna_422(client):
    invalido = {
        **CLIENTE,
        "cpf": "111.444.777-36",
        "email": "joao@",
        "nome": "João 1",
        "data_nascimento": "2020-01-01",
    }
    resposta = client.post("/clientes", json=invalido)
    assert resposta.status_code == 422
    campos_com_erro = {erro["loc"][-1] for erro in resposta.json()["detail"]}
    assert campos_com_erro == {"cpf", "email", "nome", "data_nascimento"}


def test_busca_cliente_inexistente_retorna_404(client):
    assert client.get("/clientes/52998224725").status_code == 404


def test_cpf_invalido_na_rota_retorna_422(client):
    assert client.get("/clientes/123").status_code == 422


def test_altera_so_os_campos_enviados(client):
    _cadastra_cliente(client)
    resposta = client.patch("/clientes/11144477735", json={"endereco": "Av. Paulista, 1106 - São Paulo"})
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["endereco"] == "Av. Paulista, 1106 - São Paulo"
    assert corpo["nome"] == CLIENTE["nome"]


def test_alterar_campo_obrigatorio_para_nulo_retorna_422(client):
    _cadastra_cliente(client)
    assert client.patch("/clientes/11144477735", json={"nome": None}).status_code == 422


def test_excluir_cliente_exclui_os_eletrodomesticos(client):
    _cadastra_cliente(client)
    eletro = _cadastra_eletro(client, CHUVEIRO)

    assert client.delete("/clientes/11144477735").status_code == 204
    assert client.get("/clientes/11144477735").status_code == 404
    assert client.get(f"/eletrodomesticos/{eletro['id']}").status_code == 404


# ---------- Eletrodomésticos ----------


def test_cadastra_lista_e_altera_eletrodomestico(client):
    _cadastra_cliente(client)
    chuveiro = _cadastra_eletro(client, CHUVEIRO)
    _cadastra_eletro(client, GELADEIRA)

    lista = client.get("/clientes/11144477735/eletrodomesticos").json()
    assert [e["modelo"] for e in lista] == ["Acqua Ultra", "BRM44HK"]

    resposta = client.patch(
        f"/eletrodomesticos/{chuveiro['id']}", json={"potencia_w": 5500, "horas_uso_dia": None}
    )
    assert resposta.status_code == 200
    assert resposta.json()["potencia_w"] == 5500
    assert resposta.json()["horas_uso_dia"] is None


def test_mesmo_modelo_duas_vezes_para_o_cliente_retorna_409(client):
    _cadastra_cliente(client)
    _cadastra_eletro(client, CHUVEIRO)
    resposta = client.post("/clientes/11144477735/eletrodomesticos", json=CHUVEIRO)
    assert resposta.status_code == 409


def test_eletrodomestico_para_cliente_inexistente_retorna_404(client):
    resposta = client.post("/clientes/52998224725/eletrodomesticos", json=CHUVEIRO)
    assert resposta.status_code == 404


def test_eficiencia_e_potencia_invalidas_retornam_422(client):
    _cadastra_cliente(client)
    resposta = client.post(
        "/clientes/11144477735/eletrodomesticos", json={**CHUVEIRO, "eficiencia": "Z", "potencia_w": 0}
    )
    assert resposta.status_code == 422


def test_exclui_eletrodomestico(client):
    _cadastra_cliente(client)
    eletro = _cadastra_eletro(client, CHUVEIRO)
    assert client.delete(f"/eletrodomesticos/{eletro['id']}").status_code == 204
    assert client.get(f"/eletrodomesticos/{eletro['id']}").status_code == 404


# ---------- Consumo ----------


def test_consumo_diario_informando_horas_e_minutos(client):
    _cadastra_cliente(client)
    eletro = _cadastra_eletro(client, CHUVEIRO)

    corpo = client.get(f"/eletrodomesticos/{eletro['id']}/consumo", params={"horas": 0, "minutos": 40}).json()
    assert corpo["consumo_kwh"] == 4.53
    assert corpo["tarifa_kwh"] == config.TARIFA_KWH
    assert corpo["custo_reais"] == round(6800 * (40 / 60) / 1000 * config.TARIFA_KWH, 2)


def test_consumo_mensal_usa_horas_cadastradas_e_tarifa_informada(client):
    _cadastra_cliente(client)
    eletro = _cadastra_eletro(client, GELADEIRA)

    corpo = client.get(
        f"/eletrodomesticos/{eletro['id']}/consumo", params={"dias": 30, "tarifa": 0.80}
    ).json()
    assert corpo["horas_por_dia"] == 24
    assert corpo["consumo_kwh"] == 54.0
    assert corpo["custo_reais"] == 43.2


def test_consumo_sem_horas_retorna_422(client):
    _cadastra_cliente(client)
    eletro = _cadastra_eletro(client, {**CHUVEIRO, "horas_uso_dia": None})
    assert client.get(f"/eletrodomesticos/{eletro['id']}/consumo").status_code == 422


def test_consumo_com_minutos_invalidos_retorna_422(client):
    _cadastra_cliente(client)
    eletro = _cadastra_eletro(client, CHUVEIRO)
    resposta = client.get(f"/eletrodomesticos/{eletro['id']}/consumo", params={"horas": 24, "minutos": 30})
    assert resposta.status_code == 422


def test_consumo_da_residencia_ordena_do_mais_caro_e_avisa_quem_ficou_de_fora(client):
    _cadastra_cliente(client)
    _cadastra_eletro(client, GELADEIRA)
    chuveiro = _cadastra_eletro(client, CHUVEIRO)
    tv = _cadastra_eletro(
        client, {**CHUVEIRO, "nome": "TV", "modelo": "X55", "potencia_w": 120, "horas_uso_dia": None}
    )

    corpo = client.get("/clientes/11144477735/consumo", params={"dias": 30}).json()

    assert [a["eletrodomestico_id"] for a in corpo["aparelhos"]][0] == chuveiro["id"]
    assert corpo["consumo_total_kwh"] == 102.0 + 54.0
    assert corpo["custo_total_reais"] == round(
        round(102.0 * config.TARIFA_KWH, 2) + round(54.0 * config.TARIFA_KWH, 2), 2
    )
    assert corpo["sem_horas_de_uso"] == [tv["id"]]


def test_estimar_potencia_pelo_consumo_mensal(client):
    corpo = client.get("/calculos/potencia", params={"consumo_kwh_mes": 54, "horas_por_dia": 24}).json()
    assert corpo["potencia_w"] == 75.0


# ---------- Admins ----------


def test_admin_nunca_devolve_a_senha(client):
    admin = {
        "cpf": "529.982.247-25",
        "email": "admin@energia.com",
        "nome": "Maria Souza",
        "senha": "Senha@123",
    }
    resposta = client.post("/admins", json=admin)
    assert resposta.status_code == 201
    assert "senha" not in resposta.json() and "senha_hash" not in resposta.json()

    assert client.patch("/admins/52998224725", json={"senha": "fraca"}).status_code == 422
    assert client.patch("/admins/52998224725", json={"senha": "OutraSenha#9"}).status_code == 200
    assert client.delete("/admins/52998224725").status_code == 204
    assert client.get("/admins/52998224725").status_code == 404
