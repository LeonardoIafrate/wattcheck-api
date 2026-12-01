"""Deixa o banco na versão mais nova, com as migrações do Alembic (pasta migracoes/).

A API chama `atualizar_banco()` ao subir, e os scripts também. Para criar uma migração depois
de mudar um modelo:

    alembic revision --autogenerate -m "o que mudou"
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text

from app import models  # noqa: F401  (registra as tabelas)
from app.database import Base, engine

RAIZ = Path(__file__).resolve().parent.parent

# Colunas que bancos de antes do Alembic podem não ter (ou ter sobrando)
_FALTANDO = {"residencia": {"uf": "VARCHAR(2)", "distribuidora_id": "VARCHAR(60)"}}
_SOBRANDO = {"usuario": ("tentativas_falhas", "travado_ate")}


def configuracao() -> Config:
    config = Config(str(RAIZ / "alembic.ini"))
    config.set_main_option("script_location", str(RAIZ / "migracoes"))
    config.attributes["configurar_logs"] = False
    return config


def _banco_antigo(conexao) -> bool:
    """Banco criado antes do Alembic: tem tabelas, mas não tem a alembic_version."""
    tabelas = set(inspect(conexao).get_table_names())
    return "usuario" in tabelas and "alembic_version" not in tabelas


def _ajustar_banco_antigo(conexao) -> list[str]:
    """Traz um banco antigo até a revisão 0001, sem perder dados."""
    feito = []
    for tabela, colunas in _FALTANDO.items():
        existentes = {c["name"] for c in inspect(conexao).get_columns(tabela)}
        for nome, tipo in colunas.items():
            if nome not in existentes:
                conexao.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}"))
                feito.append(f"coluna {tabela}.{nome} criada")
    for tabela, colunas in _SOBRANDO.items():
        existentes = {c["name"] for c in inspect(conexao).get_columns(tabela)}
        for nome in colunas:
            if nome in existentes:
                conexao.execute(text(f"ALTER TABLE {tabela} DROP COLUMN {nome}"))
                feito.append(f"coluna {tabela}.{nome} removida")
    # Tabelas que vieram depois (conta_luz, tentativa_ip...) entram com o formato da 0001
    Base.metadata.create_all(bind=conexao)
    return feito


def atualizar_banco(motor: Engine = engine) -> list[str]:
    """Aplica as migrações que faltam. Devolve o que precisou ajustar num banco antigo."""
    config = configuracao()
    feito: list[str] = []
    with motor.begin() as conexao:
        config.attributes["conexao"] = conexao
        if _banco_antigo(conexao):
            feito = _ajustar_banco_antigo(conexao)
            command.stamp(config, "0001")
            feito.append("banco antigo marcado na revisão 0001")
        command.upgrade(config, "head")
    return feito
