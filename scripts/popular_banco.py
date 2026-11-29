"""Cria o banco e cadastra uma casa de exemplo para testar a API pelo Swagger.

Uso: python -m scripts.popular_banco
"""

from datetime import date

from app import models
from app.database import Base, SessionLocal, engine
from app.seguranca import hash_senha

CPF_CLIENTE = "11144477735"

APARELHOS = [
    ("Chuveiro elétrico", "Lorenzetti", "Acqua Ultra", "E", 6800, 0.5),
    ("Geladeira", "Brastemp", "BRM44HK", "A", 75, 24),
    ("Ar-condicionado 9000 BTU", "LG", "S4-Q09WA51A", "A", 820, 6),
    ("Televisão", "Samsung", "UN50CU7700", "A", 110, 5),
    ("Máquina de lavar", "Electrolux", "LES11", "A", 500, 1),
    ("Micro-ondas", "Panasonic", "NN-ST27LW", "B", 1200, 0.25),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.get(models.Cliente, CPF_CLIENTE):
            print("O banco já tem os dados de exemplo.")
            return

        db.add(
            models.Admin(
                cpf="52998224725",
                email="admin@energia.com",
                nome="Maria Souza",
                senha_hash=hash_senha("Senha@123"),
            )
        )
        cliente = models.Cliente(
            cpf=CPF_CLIENTE,
            email="joao@email.com",
            nome="João da Silva",
            endereco="Rua Celso Daniel, 12 - Santo André",
            data_nascimento=date(1990, 5, 20),
        )
        cliente.eletrodomesticos = [
            models.Eletrodomestico(nome=n, marca=m, modelo=mod, eficiencia=ef, potencia_w=w, horas_uso_dia=h)
            for n, m, mod, ef, w, h in APARELHOS
        ]
        db.add(cliente)
        db.commit()
        print(f"Dados de exemplo criados. Teste GET /clientes/{CPF_CLIENTE}/consumo")


if __name__ == "__main__":
    main()
