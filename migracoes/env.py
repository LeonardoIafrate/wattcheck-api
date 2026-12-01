"""Liga o Alembic aos modelos e ao banco da API."""

from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  (registra as tabelas no Base)
from app.database import Base, engine

if context.config.config_file_name and context.config.attributes.get("configurar_logs", True):
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def rodar() -> None:
    conexao = context.config.attributes.get("conexao")
    if conexao is not None:
        _migrar(conexao)
        return
    with engine.connect() as conexao:
        _migrar(conexao)


def _migrar(conexao) -> None:
    context.configure(
        connection=conexao,
        target_metadata=Base.metadata,
        # O SQLite não altera colunas no lugar: o modo batch recria a tabela por baixo
        render_as_batch=conexao.dialect.name == "sqlite",
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Rode as migrações com o banco ligado (sem --sql).")
rodar()
