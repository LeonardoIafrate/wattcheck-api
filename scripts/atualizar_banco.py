"""Deixa o banco na versão mais nova (o mesmo que a API faz ao subir).

    python -m scripts.atualizar_banco

Bancos criados antes do Alembic também funcionam: as colunas que faltam são criadas, sem perder
dados, e o banco passa a ser acompanhado pelas migrações. Rodar de novo não faz nada."""

from app.migracoes import atualizar_banco


def main() -> None:
    feito = atualizar_banco()
    if feito:
        print("Banco antigo ajustado: " + "; ".join(feito) + ".")
    print("O banco está na versão mais nova.")


if __name__ == "__main__":
    main()
