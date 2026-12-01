"""Cria o banco com dados de exemplo para testar a API pelo Swagger.

Uso: python -m scripts.popular_banco

Só roda num banco sem nenhuma das contas abaixo (nem o mesmo e-mail nem o mesmo CPF). Para não
mexer no seu energia.db, crie um banco separado só para os exemplos (PowerShell):
  $env:DATABASE_URL="sqlite:///./exemplo.db"; python -m scripts.popular_banco

Contas criadas (senha de todas: Senha@123):
  joao@email.com   dono da "Casa da família Silva", com 6 aparelhos
  maria@email.com  membro da casa do João (convite aceito)
  pedro@email.com  convidado pelo João, com o convite ainda pendente
  admin@energia.com administrador
"""

from datetime import date

from sqlalchemy import select

from app import models
from app.database import SessionLocal
from app.migracoes import atualizar_banco
from app.seguranca import hash_senha

SENHA = "Senha@123"

APARELHOS = [
    ("Chuveiro elétrico", "Lorenzetti", "Acqua Ultra", "E", 6800, 0.5),
    ("Geladeira", "Brastemp", "BRM44HK", "A", 75, 24),
    ("Ar-condicionado 9000 BTU", "LG", "S4-Q09WA51A", "A", 820, 6),
    ("Televisão", "Samsung", "UN50CU7700", "A", 110, 5),
    ("Máquina de lavar", "Electrolux", "LES11", "A", 500, 1),
    ("Micro-ondas", "Panasonic", "NN-ST27LW", "B", 1200, 0.25),
]


def _usuario(cpf, email, nome, nascimento, papel=models.PAPEL_CLIENTE):
    return models.Usuario(
        cpf=cpf,
        email=email,
        nome=nome,
        data_nascimento=nascimento,
        senha_hash=hash_senha(SENHA),
        papel=papel,
    )


def main() -> None:
    atualizar_banco()
    with SessionLocal() as db:
        joao = _usuario("11144477735", "joao@email.com", "João da Silva", date(1990, 5, 20))
        maria = _usuario("52998224725", "maria@email.com", "Maria da Silva", date(1992, 8, 3))
        pedro = _usuario("39053344705", "pedro@email.com", "Pedro Souza", date(2001, 1, 15))
        admin = _usuario(
            "98765432100", "admin@energia.com", "Ana Admin", date(1985, 3, 10), models.PAPEL_ADMIN
        )
        contas = [joao, maria, pedro, admin]
        emails, cpfs = [c.email for c in contas], [c.cpf for c in contas]
        repetidas = db.scalars(
            select(models.Usuario).where(models.Usuario.email.in_(emails) | models.Usuario.cpf.in_(cpfs))
        ).all()
        if repetidas:
            print("O banco já tem contas com o e-mail ou o CPF dos exemplos:")
            print("  " + ", ".join(sorted(c.email for c in repetidas)))
            print("Use um banco separado para os exemplos (veja o topo deste arquivo).")
            return
        db.add_all(contas)
        db.flush()

        casa = models.Residencia(
            nome="Casa da família Silva", endereco="Rua Celso Daniel, 12 - Santo André", uf="SP"
        )
        casa.dono_id = joao.id
        casa.membros = [models.Membro(usuario_id=joao.id), models.Membro(usuario_id=maria.id)]
        casa.eletrodomesticos = [
            models.Eletrodomestico(nome=n, marca=m, modelo=mod, eficiencia=ef, potencia_w=w, horas_uso_dia=h)
            for n, m, mod, ef, w, h in APARELHOS
        ]
        casa.convites = [
            models.Convite(convidado_id=maria.id, status=models.CONVITE_ACEITO),
            models.Convite(convidado_id=pedro.id, status=models.CONVITE_PENDENTE),
        ]
        casa.contas_luz = [
            models.ContaLuz(mes="2026-10", kwh=412, valor_reais=389.40),
            models.ContaLuz(mes="2026-11", kwh=398, valor_reais=371.20),
        ]
        db.add(casa)
        db.commit()
        print("Dados de exemplo criados.")
        print(f"Entre com joao@email.com / {SENHA} e teste GET /residencias/{casa.id}/consumo")


if __name__ == "__main__":
    main()
