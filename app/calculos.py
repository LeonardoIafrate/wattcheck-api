"""Regras de consumo de energia. Funções puras, sem banco, fáceis de testar."""


def horas_totais(horas: int, minutos: int = 0) -> float:
    """Converte horas e minutos em horas decimais (ex.: 1h30 -> 1.5)."""
    if horas < 0 or not 0 <= minutos <= 59:
        raise ValueError("Use horas >= 0 e minutos entre 0 e 59")
    total = horas + minutos / 60
    if total > 24:
        raise ValueError("O uso diário não pode passar de 24 horas")
    return total


def consumo_kwh(potencia_w: float, horas_por_dia: float, dias: int = 1) -> float:
    """Energia consumida em kWh: potência (W) x horas de uso x dias / 1000."""
    if potencia_w <= 0:
        raise ValueError("A potência precisa ser maior que zero")
    if dias < 1:
        raise ValueError("O número de dias precisa ser pelo menos 1")
    return potencia_w * horas_por_dia * dias / 1000


def custo_reais(kwh: float, tarifa: float) -> float:
    """Custo em reais para uma quantidade de kWh e uma tarifa em R$/kWh."""
    if tarifa < 0:
        raise ValueError("A tarifa não pode ser negativa")
    return kwh * tarifa


def tarifa_com_bandeira(tarifa: float, adicional_bandeira: float) -> float:
    """Tarifa final em R$/kWh: a tarifa da distribuidora mais o adicional da bandeira do mês."""
    if tarifa < 0 or adicional_bandeira < 0:
        raise ValueError("A tarifa e o adicional da bandeira não podem ser negativos")
    return tarifa + adicional_bandeira


def potencia_por_consumo(consumo_kwh_mes: float, horas_por_dia: float, dias: int = 30) -> float:
    """Estima a potência (W) de um aparelho a partir do consumo mensal informado
    na etiqueta (kWh/mês) e de quantas horas por dia ele fica ligado."""
    if consumo_kwh_mes <= 0 or horas_por_dia <= 0 or dias < 1:
        raise ValueError("Consumo, horas e dias precisam ser maiores que zero")
    return consumo_kwh_mes * 1000 / (dias * horas_por_dia)
