import pytest

from app import calculos


def test_horas_totais_converte_minutos():
    assert calculos.horas_totais(1, 30) == 1.5
    assert calculos.horas_totais(0, 40) == pytest.approx(0.6667, abs=1e-4)


@pytest.mark.parametrize("horas, minutos", [(-1, 0), (1, 60), (24, 1), (25, 0)])
def test_horas_totais_rejeita_valores_impossiveis(horas, minutos):
    with pytest.raises(ValueError):
        calculos.horas_totais(horas, minutos)


def test_consumo_diario_chuveiro():
    # 6800 W por 40 minutos = 4,53 kWh no dia
    kwh = calculos.consumo_kwh(6800, calculos.horas_totais(0, 40))
    assert kwh == pytest.approx(4.533, abs=1e-3)


def test_consumo_mensal_multiplica_pelos_dias():
    diario = calculos.consumo_kwh(75, 24)
    assert calculos.consumo_kwh(75, 24, dias=30) == pytest.approx(diario * 30)
    assert diario == pytest.approx(1.8)


def test_consumo_rejeita_potencia_ou_dias_invalidos():
    with pytest.raises(ValueError):
        calculos.consumo_kwh(0, 1)
    with pytest.raises(ValueError):
        calculos.consumo_kwh(100, 1, dias=0)


def test_custo_em_reais():
    assert calculos.custo_reais(136, 0.65) == pytest.approx(88.40)
    with pytest.raises(ValueError):
        calculos.custo_reais(10, -1)


def test_potencia_por_consumo_e_o_inverso_do_consumo():
    potencia = calculos.potencia_por_consumo(54, horas_por_dia=24, dias=30)
    assert potencia == pytest.approx(75)
    assert calculos.consumo_kwh(potencia, 24, 30) == pytest.approx(54)


def test_tarifa_com_bandeira():
    assert calculos.tarifa_com_bandeira(0.79, 0.01885) == pytest.approx(0.80885)
    assert calculos.tarifa_com_bandeira(0.79, 0) == 0.79
    with pytest.raises(ValueError):
        calculos.tarifa_com_bandeira(0.79, -0.01)
