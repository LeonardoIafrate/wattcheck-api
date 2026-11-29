"""Gera docs/modelo.sql a partir das tabelas do SQLAlchemy (python -m scripts.gerar_ddl)."""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.schema import CreateIndex, CreateTable

from app import models  # noqa: F401  (registra as tabelas)
from app.database import Base

engine = create_engine("sqlite://")
partes = ["-- Modelo do banco (SQLite). Gerado por scripts/gerar_ddl.py\n"]
for tabela in Base.metadata.sorted_tables:
    partes.append(str(CreateTable(tabela).compile(engine)).strip() + ";\n")
    for indice in tabela.indexes:
        partes.append(str(CreateIndex(indice).compile(engine)).strip() + ";\n")
Path("docs/modelo.sql").write_text("\n".join(partes), encoding="utf-8")
print("docs/modelo.sql atualizado")
