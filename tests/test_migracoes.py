"""As migrações do Alembic criam exatamente o banco que os modelos descrevem."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.pool import StaticPool

from app.database import Base, criar_engine
from app.migracoes import atualizar_banco


@pytest.fixture()
def motor():
    motor = criar_engine("sqlite://", poolclass=StaticPool)
    yield motor
    motor.dispose()


def _diferencas(motor):
    with motor.connect() as conexao:
        return compare_metadata(MigrationContext.configure(conexao), Base.metadata)


def _versao(motor):
    with motor.connect() as conexao:
        return conexao.execute(text("SELECT version_num FROM alembic_version")).scalar()


def test_banco_novo_fica_igual_aos_modelos(motor):
    assert atualizar_banco(motor) == []
    assert _diferencas(motor) == []
    assert _versao(motor) is not None


def test_rodar_de_novo_nao_muda_nada(motor):
    atualizar_banco(motor)
    versao = _versao(motor)
    assert atualizar_banco(motor) == []
    assert _versao(motor) == versao


def test_banco_de_antes_do_alembic_e_ajustado_sem_perder_dados(motor):
    Base.metadata.create_all(bind=motor)
    with motor.begin() as conexao:
        # Como um banco das primeiras versões: sem conta de luz, sem UF e com as colunas velhas
        conexao.execute(text("DROP TABLE conta_luz"))
        conexao.execute(text("ALTER TABLE residencia DROP COLUMN uf"))
        conexao.execute(text("ALTER TABLE usuario ADD COLUMN tentativas_falhas INTEGER"))
        conexao.execute(
            text(
                "INSERT INTO usuario (cpf, email, nome, data_nascimento, senha_hash, papel, ativo) "
                "VALUES ('11144477735', 'joao@email.com', 'João', '1990-05-20', 'x', 'cliente', 1)"
            )
        )

    feito = atualizar_banco(motor)

    assert "coluna residencia.uf criada" in feito
    assert "coluna usuario.tentativas_falhas removida" in feito
    assert "conta_luz" in inspect(motor).get_table_names()
    assert _diferencas(motor) == []
    with motor.connect() as conexao:
        assert conexao.execute(text("SELECT email FROM usuario")).scalar() == "joao@email.com"
