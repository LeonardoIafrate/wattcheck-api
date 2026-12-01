"""Acrescenta ao energia.db as colunas criadas depois da primeira versão do banco.

Para quem já tinha o banco: `python -m scripts.atualizar_banco`. Bancos novos já nascem
com as colunas. Rodar de novo não faz nada."""

from sqlalchemy import inspect, text

from app import models  # noqa: F401  (registra as tabelas)
from app.database import Base, engine

COLUNAS = {
    "residencia": {"uf": "VARCHAR(2)", "distribuidora_id": "VARCHAR(60)"},
}
# Colunas de uma versão intermediária que foram trocadas pela tabela tentativa_login
REMOVIDAS = {"usuario": ("tentativas_falhas", "travado_ate")}


def main() -> None:
    criadas, removidas = [], []
    with engine.begin() as conexao:
        for tabela, colunas in COLUNAS.items():
            existentes = {c["name"] for c in inspect(conexao).get_columns(tabela)}
            for nome, tipo in colunas.items():
                if nome not in existentes:
                    conexao.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}"))
                    criadas.append(f"{tabela}.{nome}")
        for tabela, colunas in REMOVIDAS.items():
            existentes = {c["name"] for c in inspect(conexao).get_columns(tabela)}
            for nome in colunas:
                if nome in existentes:
                    conexao.execute(text(f"ALTER TABLE {tabela} DROP COLUMN {nome}"))
                    removidas.append(f"{tabela}.{nome}")
    # Tabelas novas (como tentativa_login) a API já cria sozinha ao subir
    Base.metadata.create_all(bind=engine)
    if not criadas and not removidas:
        print("O banco já está atualizado.")
        return
    if criadas:
        print(f"Colunas criadas: {', '.join(criadas)}.")
    if removidas:
        print(f"Colunas removidas: {', '.join(removidas)}.")
    if "residencia.uf" in criadas:
        print("As casas que já existiam ficam sem estado e usam a TARIFA_KWH do .env até o dono")
        print("informar a UF em PATCH /residencias/{id}.")


if __name__ == "__main__":
    main()
