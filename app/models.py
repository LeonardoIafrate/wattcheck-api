"""Tabelas do banco."""

from datetime import date

from sqlalchemy import CheckConstraint, Date, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Admin(Base):
    __tablename__ = "admin"
    __table_args__ = (UniqueConstraint("email", name="uq_admin_email"),)

    cpf: Mapped[str] = mapped_column(String(11), primary_key=True)
    email: Mapped[str] = mapped_column(String(120))
    nome: Mapped[str] = mapped_column(String(100))
    senha_hash: Mapped[str] = mapped_column(String(60))


class Cliente(Base):
    __tablename__ = "cliente"
    __table_args__ = (UniqueConstraint("email", name="uq_cliente_email"),)

    cpf: Mapped[str] = mapped_column(String(11), primary_key=True)
    email: Mapped[str] = mapped_column(String(120))
    nome: Mapped[str] = mapped_column(String(100))
    endereco: Mapped[str] = mapped_column(String(150))
    data_nascimento: Mapped[date] = mapped_column(Date)

    eletrodomesticos: Mapped[list["Eletrodomestico"]] = relationship(
        back_populates="cliente", cascade="all, delete-orphan", passive_deletes=True
    )


class Eletrodomestico(Base):
    __tablename__ = "eletrodomestico"
    __table_args__ = (
        UniqueConstraint("cliente_cpf", "modelo", name="uq_eletro_cliente_modelo"),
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
    cliente_cpf: Mapped[str] = mapped_column(
        String(11), ForeignKey("cliente.cpf", ondelete="CASCADE", name="fk_eletro_cliente"), index=True
    )

    cliente: Mapped[Cliente] = relationship(back_populates="eletrodomesticos")
