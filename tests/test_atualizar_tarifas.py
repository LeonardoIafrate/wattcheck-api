import csv
import io
from datetime import date

from scripts.atualizar_tarifas import aplicar, normaliza, tarifas_b1

CABECALHO = (
    "SigAgente;DatInicioVigencia;DatFimVigencia;DscBaseTarifaria;DscSubGrupo;DscModalidadeTarifaria;"
    "DscClasse;DscSubClasse;DscDetalhe;DscUnidadeTerciaria;VlrTUSD;VlrTE"
)
B1 = "Tarifa de Aplicação;B1;Convencional;Residencial;Residencial;Não se aplica;MWh"


def _linhas(*corpo: str):
    return csv.DictReader(io.StringIO("\n".join([CABECALHO, *corpo])), delimiter=";")


def test_pega_a_tarifa_b1_vigente_e_converte_para_kwh():
    linhas = _linhas(
        f"ENEL SP;2025-07-04;2026-07-03;{B1};400,00;350,00",  # vencida
        f"ENEL SP;2026-07-04;2027-07-03;{B1};430,10;359,30",  # vigente
        "ENEL SP;2026-07-04;2027-07-03;Tarifa de Aplicação;B3;Convencional;Comercial;Comercial;"
        "Não se aplica;MWh;500,00;400,00",  # outra classe
    )
    assert tarifas_b1(linhas, date(2026, 11, 30)) == {"enelsp": (0.7894, "2027-07-03")}


def test_aplica_pela_sigla_e_lista_quem_nao_foi_encontrado():
    dados = {
        "distribuidoras": [
            {
                "nome": "Enel Distribuição São Paulo",
                "siglas_aneel": ["ENEL SP"],
                "tarifa_kwh": 0.7,
                "vigente_ate": "x",
            },
            {"nome": "Cerim", "siglas_aneel": [], "tarifa_kwh": 0.9, "vigente_ate": "y"},
        ]
    }
    mudou, nao_achou, usadas = aplicar(dados, {"enelsp": (0.7894, "2027-07-03")})
    assert mudou == [("Enel Distribuição São Paulo", 0.7, 0.7894)]
    assert nao_achou == ["Cerim"]
    assert usadas == {"enelsp"}
    assert dados["distribuidoras"][0]["tarifa_kwh"] == 0.7894


def test_normaliza_tira_acento_e_simbolos():
    assert normaliza("CPFL-Paulista") == "cpflpaulista"
    assert normaliza("Força e Luz João Cesa") == "forcaeluzjoaocesa"


def test_tarifa_vencida_sem_nova_publicada_fica_a_ultima():
    linhas = _linhas(f"CERIM;2025-11-30;2026-11-29;{B1};500,00;382,30")
    assert tarifas_b1(linhas, date(2026, 11, 30)) == {"cerim": (0.8823, "2026-11-29")}


def test_tarifa_que_ainda_nao_comecou_e_ignorada():
    linhas = _linhas(
        f"LIGHT;2026-03-15;2027-03-14;{B1};500,00;447,90",
        f"LIGHT;2027-03-15;2028-03-14;{B1};600,00;447,90",
    )
    assert tarifas_b1(linhas, date(2026, 11, 30)) == {"light": (0.9479, "2027-03-14")}


def test_distribuidora_que_deixou_de_existir_nao_aparece():
    linhas = _linhas(f"CPFL JAGUARI;2017-03-01;2018-02-28;{B1};300,00;200,00")
    assert tarifas_b1(linhas, date(2026, 11, 30)) == {}
