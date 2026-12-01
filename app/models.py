"""Tabelas do banco."""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

PAPEL_CLIENTE = "cliente"
PAPEL_ADMIN = "admin"

CONVITE_PENDENTE = "pendente"
CONVITE_ACEITO = "aceito"
CONVITE_RECUSADO = "recusado"
CONVITE_CANCELADO = "cancelado"


class Usuario(Base):
    __tablename__ = "usuario"
    __table_args__ = (
        UniqueConstraint("cpf", name="uq_usuario_cpf"),
        UniqueConstraint("email", name="uq_usuario_email"),
        CheckConstraint("papel IN ('cliente', 'admin')", name="ck_usuario_papel"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cpf: Mapped[str] = mapped_column(String(11))
    email: Mapped[str] = mapped_column(String(120))
    nome: Mapped[str] = mapped_column(String(100))
    data_nascimento: Mapped[date] = mapped_column(Date)
    senha_hash: Mapped[str] = mapped_column(String(60))
    papel: Mapped[str] = mapped_column(String(10), default=PAPEL_CLIENTE)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

    vinculos: Mapped[list["Membro"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def is_admin(self) -> bool:
        return self.papel == PAPEL_ADMIN


class Residencia(Base):
    """A casa (a "família"): tem um dono, membros, endereço e eletrodomésticos."""

    __tablename__ = "residencia"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(60))
    endereco: Mapped[str] = mapped_column(String(150))
    # Estado e distribuidora definem a tarifa padrão da casa (veja app/tarifas.py).
    # Nulos só em bancos criados antes dessa regra: aí vale a tarifa do .env.
    uf: Mapped[str | None] = mapped_column(String(2), nullable=True)
    distribuidora_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    dono_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuario.id", ondelete="CASCADE", name="fk_residencia_dono"), index=True
    )

    dono: Mapped[Usuario] = relationship()
    membros: Mapped[list["Membro"]] = relationship(
        back_populates="residencia", cascade="all, delete-orphan", passive_deletes=True
    )
    eletrodomesticos: Mapped[list["Eletrodomestico"]] = relationship(
        back_populates="residencia", cascade="all, delete-orphan", passive_deletes=True
    )
    convites: Mapped[list["Convite"]] = relationship(
        back_populates="residencia", cascade="all, delete-orphan", passive_deletes=True
    )
    contas_luz: Mapped[list["ContaLuz"]] = relationship(
        back_populates="residencia", cascade="all, delete-orphan", passive_deletes=True
    )


class Membro(Base):
    """Quem tem acesso a uma residência. O dono também aparece aqui."""

    __tablename__ = "membro"

    residencia_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("residencia.id", ondelete="CASCADE", name="fk_membro_residencia"),
        primary_key=True,
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuario.id", ondelete="CASCADE", name="fk_membro_usuario"), primary_key=True
    )
    entrou_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    residencia: Mapped[Residencia] = relationship(back_populates="membros")
    usuario: Mapped[Usuario] = relationship(back_populates="vinculos")


class Convite(Base):
    __tablename__ = "convite"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pendente', 'aceito', 'recusado', 'cancelado')", name="ck_convite_status"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    residencia_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("residencia.id", ondelete="CASCADE", name="fk_convite_residencia"), index=True
    )
    convidado_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuario.id", ondelete="CASCADE", name="fk_convite_convidado"), index=True
    )
    status: Mapped[str] = mapped_column(String(10), default=CONVITE_PENDENTE)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    respondido_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    residencia: Mapped[Residencia] = relationship(back_populates="convites")
    convidado: Mapped[Usuario] = relationship()


class Eletrodomestico(Base):
    __tablename__ = "eletrodomestico"
    __table_args__ = (
        UniqueConstraint("residencia_id", "modelo", name="uq_eletro_residencia_modelo"),
        CheckConstraint("potencia_w > 0", name="ck_eletro_potencia"),
        CheckConstraint(
            "horas_uso_dia IS NULL OR (horas_uso_dia >= 0 AND horas_uso_dia <= 24)", name="ck_eletro_horas"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(60))
    marca: Mapped[str] = mapped_column(String(60))
    modelo: Mapped[str] = mapped_column(String(60))
    eficiencia: Mapped[str] = mapped_column(String(4))
    potencia_w: Mapped[float] = mapped_column(Float)
    horas_uso_dia: Mapped[float | None] = mapped_column(Float, nullable=True)
    residencia_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("residencia.id", ondelete="CASCADE", name="fk_eletro_residencia"), index=True
    )

    residencia: Mapped[Residencia] = relationship(back_populates="eletrodomesticos")


class TentativaLogin(Base):
    """Senhas erradas seguidas por e-mail, para travar quem tenta adivinhar a senha.

    Fica fora da tabela usuario de propósito: e-mails que não têm conta também são contados
    e travados, então a resposta não revela quem tem conta."""

    __tablename__ = "tentativa_login"

    email: Mapped[str] = mapped_column(String(120), primary_key=True)
    falhas: Mapped[int] = mapped_column(Integer, default=0)
    travado_ate: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RedefinicaoSenha(Base):
    """Pedido de "esqueci minha senha". Guarda só o hash do código: quem lê o banco não
    consegue usar o link. Vale 30 minutos e uma vez só."""

    __tablename__ = "redefinicao_senha"
    __table_args__ = (UniqueConstraint("codigo_hash", name="uq_redefinicao_codigo"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuario.id", ondelete="CASCADE", name="fk_redefinicao_usuario"), index=True
    )
    codigo_hash: Mapped[str] = mapped_column(String(64))
    expira_em: Mapped[datetime] = mapped_column(DateTime)
    usado_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    usuario: Mapped[Usuario] = relationship()


class TentativaIp(Base):
    """Senhas erradas por IP, em qualquer e-mail. Pega quem testa uma senha comum em muitas
    contas, o que a trava por e-mail (tentativa_login) não vê."""

    __tablename__ = "tentativa_ip"

    ip: Mapped[str] = mapped_column(String(45), primary_key=True)
    falhas: Mapped[int] = mapped_column(Integer, default=0)
    janela_inicio: Mapped[datetime] = mapped_column(DateTime)
    travado_ate: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ContaLuz(Base):
    """O kWh e o valor que vieram na conta de luz de um mês, para comparar com a estimativa
    dos aparelhos cadastrados."""

    __tablename__ = "conta_luz"
    __table_args__ = (
        UniqueConstraint("residencia_id", "mes", name="uq_conta_luz_residencia_mes"),
        CheckConstraint("kwh > 0", name="ck_conta_luz_kwh"),
        CheckConstraint("valor_reais IS NULL OR valor_reais >= 0", name="ck_conta_luz_valor"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    residencia_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("residencia.id", ondelete="CASCADE", name="fk_conta_luz_residencia"), index=True
    )
    mes: Mapped[str] = mapped_column(String(7))  # AAAA-MM
    kwh: Mapped[float] = mapped_column(Float)
    valor_reais: Mapped[float | None] = mapped_column(Float, nullable=True)

    residencia: Mapped[Residencia] = relationship(back_populates="contas_luz")
