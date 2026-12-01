"""Tabelas iniciais: o banco inteiro como estava antes do Alembic.

Revisão: 0001
Anterior: nenhuma (primeira versão)
Criada em: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tentativa_ip",
        sa.Column("ip", sa.String(length=45), nullable=False),
        sa.Column("falhas", sa.Integer(), nullable=False),
        sa.Column("janela_inicio", sa.DateTime(), nullable=False),
        sa.Column("travado_ate", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("ip"),
    )
    op.create_table(
        "tentativa_login",
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("falhas", sa.Integer(), nullable=False),
        sa.Column("travado_ate", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("email"),
    )
    op.create_table(
        "usuario",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cpf", sa.String(length=11), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("data_nascimento", sa.Date(), nullable=False),
        sa.Column("senha_hash", sa.String(length=60), nullable=False),
        sa.Column("papel", sa.String(length=10), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False),
        sa.CheckConstraint("papel IN ('cliente', 'admin')", name="ck_usuario_papel"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cpf", name="uq_usuario_cpf"),
        sa.UniqueConstraint("email", name="uq_usuario_email"),
    )
    op.create_table(
        "redefinicao_senha",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("codigo_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_em", sa.DateTime(), nullable=False),
        sa.Column("usado_em", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuario.id"], name="fk_redefinicao_usuario", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo_hash", name="uq_redefinicao_codigo"),
    )
    with op.batch_alter_table("redefinicao_senha", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_redefinicao_senha_usuario_id"), ["usuario_id"], unique=False)

    op.create_table(
        "residencia",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(length=60), nullable=False),
        sa.Column("endereco", sa.String(length=150), nullable=False),
        sa.Column("uf", sa.String(length=2), nullable=True),
        sa.Column("distribuidora_id", sa.String(length=60), nullable=True),
        sa.Column("dono_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["dono_id"], ["usuario.id"], name="fk_residencia_dono", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("residencia", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_residencia_dono_id"), ["dono_id"], unique=False)

    op.create_table(
        "conta_luz",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("residencia_id", sa.Integer(), nullable=False),
        sa.Column("mes", sa.String(length=7), nullable=False),
        sa.Column("kwh", sa.Float(), nullable=False),
        sa.Column("valor_reais", sa.Float(), nullable=True),
        sa.CheckConstraint("kwh > 0", name="ck_conta_luz_kwh"),
        sa.CheckConstraint("valor_reais IS NULL OR valor_reais >= 0", name="ck_conta_luz_valor"),
        sa.ForeignKeyConstraint(
            ["residencia_id"], ["residencia.id"], name="fk_conta_luz_residencia", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("residencia_id", "mes", name="uq_conta_luz_residencia_mes"),
    )
    with op.batch_alter_table("conta_luz", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_conta_luz_residencia_id"), ["residencia_id"], unique=False)

    op.create_table(
        "convite",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("residencia_id", sa.Integer(), nullable=False),
        sa.Column("convidado_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("criado_em", sa.DateTime(), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.Column("respondido_em", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pendente', 'aceito', 'recusado', 'cancelado')", name="ck_convite_status"
        ),
        sa.ForeignKeyConstraint(
            ["convidado_id"], ["usuario.id"], name="fk_convite_convidado", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["residencia_id"], ["residencia.id"], name="fk_convite_residencia", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("convite", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_convite_convidado_id"), ["convidado_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_convite_residencia_id"), ["residencia_id"], unique=False)

    op.create_table(
        "eletrodomestico",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(length=60), nullable=False),
        sa.Column("marca", sa.String(length=60), nullable=False),
        sa.Column("modelo", sa.String(length=60), nullable=False),
        sa.Column("eficiencia", sa.String(length=4), nullable=False),
        sa.Column("potencia_w", sa.Float(), nullable=False),
        sa.Column("horas_uso_dia", sa.Float(), nullable=True),
        sa.Column("residencia_id", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "horas_uso_dia IS NULL OR (horas_uso_dia >= 0 AND horas_uso_dia <= 24)", name="ck_eletro_horas"
        ),
        sa.CheckConstraint("potencia_w > 0", name="ck_eletro_potencia"),
        sa.ForeignKeyConstraint(
            ["residencia_id"], ["residencia.id"], name="fk_eletro_residencia", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("residencia_id", "modelo", name="uq_eletro_residencia_modelo"),
    )
    with op.batch_alter_table("eletrodomestico", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_eletrodomestico_residencia_id"), ["residencia_id"], unique=False)

    op.create_table(
        "membro",
        sa.Column("residencia_id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("entrou_em", sa.DateTime(), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.ForeignKeyConstraint(
            ["residencia_id"], ["residencia.id"], name="fk_membro_residencia", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuario.id"], name="fk_membro_usuario", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("residencia_id", "usuario_id"),
    )


def downgrade() -> None:
    op.drop_table("membro")
    with op.batch_alter_table("eletrodomestico", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_eletrodomestico_residencia_id"))

    op.drop_table("eletrodomestico")
    with op.batch_alter_table("convite", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_convite_residencia_id"))
        batch_op.drop_index(batch_op.f("ix_convite_convidado_id"))

    op.drop_table("convite")
    with op.batch_alter_table("conta_luz", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_conta_luz_residencia_id"))

    op.drop_table("conta_luz")
    with op.batch_alter_table("residencia", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_residencia_dono_id"))

    op.drop_table("residencia")
    with op.batch_alter_table("redefinicao_senha", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_redefinicao_senha_usuario_id"))

    op.drop_table("redefinicao_senha")
    op.drop_table("usuario")
    op.drop_table("tentativa_login")
    op.drop_table("tentativa_ip")
