"""Acrescenta ao energia.db as colunas criadas depois da primeira versão do banco.

Para quem já tinha o banco: `python -m scripts.atualizar_banco`. Bancos novos já nascem
com as colunas. Rodar de novo não faz nada."""

from sqlalchemy import inspect, text

from app.database import engine

COLUNAS = {
    "residencia": {"uf": "VARCHAR(2)", "distribuidora_id": "VARCHAR(60)"},
    "usuario": {"tentativas_falhas": "INTEGER NOT NULL DEFAULT 0", "travado_ate": "DATETIME"},
}


def main() -> None:
    criadas = []
    with engine.begin() as conexao:
        for tabela, colunas in COLUNAS.items():
            existentes = {c["name"] for c in inspect(conexao).get_columns(tabela)}
            for nome, tipo in colunas.items():
                if nome not in existentes:
                    conexao.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}"))
                    criadas.append(f"{tabela}.{nome}")
    if not criadas:
        print("O banco já está atualizado.")
        return
    print(f"Colunas criadas: {', '.join(criadas)}.")
    if "residencia.uf" in criadas:
        print("As casas que já existiam ficam sem estado e usam a TARIFA_KWH do .env até o dono")
        print("informar a UF em PATCH /residencias/{id}.")


if __name__ == "__main__":
    main()
