"""Cria o primeiro administrador pelo terminal.

Pela API, só um administrador pode criar outro. Por isso o primeiro é criado aqui:

    python -m scripts.criar_admin
"""

import getpass
from datetime import date

from pydantic import ValidationError
from sqlalchemy import or_, select

from app import models, schemas
from app.database import SessionLocal
from app.migracoes import atualizar_banco
from app.seguranca import hash_senha


def main() -> None:
    atualizar_banco()
    print("Novo administrador")
    try:
        dados = schemas.UsuarioCriar(
            cpf=input("CPF: "),
            email=input("E-mail: "),
            nome=input("Nome: "),
            data_nascimento=date.fromisoformat(input("Data de nascimento (AAAA-MM-DD): ")),
            senha=getpass.getpass("Senha: "),
        )
    except (ValidationError, ValueError) as erro:
        print(f"Dados inválidos:\n{erro}")
        return

    with SessionLocal() as db:
        existe = db.scalar(
            select(models.Usuario).where(
                or_(models.Usuario.cpf == dados.cpf, models.Usuario.email == dados.email)
            )
        )
        if existe:
            print("Já existe uma conta com este CPF ou e-mail.")
            return
        db.add(
            models.Usuario(
                cpf=dados.cpf,
                email=dados.email,
                nome=dados.nome,
                data_nascimento=dados.data_nascimento,
                senha_hash=hash_senha(dados.senha),
                papel=models.PAPEL_ADMIN,
            )
        )
        db.commit()
    print("Administrador criado. Entre em /auth/login com este e-mail e senha.")


if __name__ == "__main__":
    main()
