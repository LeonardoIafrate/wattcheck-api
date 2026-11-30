"""Acrescenta ao energia.db as colunas novas da residência (uf e distribuidora_id).

Para quem já tinha o banco antes da tarifa por estado: `python -m scripts.atualizar_banco`.
Bancos novos já nascem com as colunas. Rodar de novo não faz nada."""

from sqlalchemy import inspect, text

from app.database import engine

COLUNAS = {"uf": "VARCHAR(2)", "distribuidora_id": "VARCHAR(60)"}


def main() -> None:
    existentes = {c["name"] for c in inspect(engine).get_columns("residencia")}
    faltando = {nome: tipo for nome, tipo in COLUNAS.items() if nome not in existentes}
    if not faltando:
        print("O banco já está atualizado.")
        return
    with engine.begin() as conexao:
        for nome, tipo in faltando.items():
            conexao.execute(text(f"ALTER TABLE residencia ADD COLUMN {nome} {tipo}"))
    print(f"Colunas criadas: {', '.join(faltando)}.")
    print("As casas que já existiam ficam sem estado e usam a TARIFA_KWH do .env até o dono")
    print("informar a UF em PATCH /residencias/{id}.")


if __name__ == "__main__":
    main()
