"""Formato dos dados que entram e saem da API (validados pelo Pydantic)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app import validacao

Eficiencia = Literal["A+++", "A++", "A+", "A", "B", "C", "D", "E", "F", "G"]

IDADE_MINIMA_CLIENTE = 18


def _cpf(valor: str | None) -> str | None:
    if valor is None:
        return None
    cpf = validacao.normaliza_cpf(valor)
    if cpf is None:
        raise ValueError("CPF inválido")
    return cpf


def _nome_pessoa(valor: str | None) -> str | None:
    if valor is None:
        return None
    if not validacao.nome_pessoa_valido(valor):
        raise ValueError("Nome inválido: use só letras e espaços")
    return " ".join(valor.split())


def _nome_aparelho(valor: str | None) -> str | None:
    if valor is None:
        return None
    if not validacao.nome_aparelho_valido(valor):
        raise ValueError("Use letras, números, espaços ou - . / +")
    return " ".join(valor.split())


def _email(valor: str | None) -> str | None:
    if valor is None:
        return None
    if not validacao.email_valido(valor):
        raise ValueError("E-mail inválido")
    return valor.strip().lower()


def _senha(valor: str | None) -> str | None:
    if valor is None:
        return None
    problemas = validacao.problemas_senha(valor)
    if problemas:
        raise ValueError("A senha precisa " + ", ".join(problemas))
    return valor


def _nascimento(valor: date | None) -> date | None:
    if valor is None:
        return None
    hoje = date.today()
    if valor.year < 1900 or valor > hoje:
        raise ValueError("Data de nascimento inválida")
    if validacao.idade_em(valor, hoje) < IDADE_MINIMA_CLIENTE:
        raise ValueError(f"O cliente precisa ter pelo menos {IDADE_MINIMA_CLIENTE} anos")
    return valor


def _endereco(valor: str | None) -> str | None:
    if valor is None:
        return None
    valor = " ".join(valor.split())
    if not 5 <= len(valor) <= 150:
        raise ValueError("O endereço precisa ter entre 5 e 150 caracteres")
    return valor


# ---------- Admin ----------


class AdminCriar(BaseModel):
    cpf: str = Field(examples=["529.982.247-25"])
    email: str = Field(examples=["admin@energia.com"])
    nome: str = Field(examples=["Maria Souza"])
    senha: str = Field(examples=["Senha@123"])

    _v_cpf = field_validator("cpf")(_cpf)
    _v_email = field_validator("email")(_email)
    _v_nome = field_validator("nome")(_nome_pessoa)
    _v_senha = field_validator("senha")(_senha)


class AdminAlterar(BaseModel):
    email: str | None = None
    nome: str | None = None
    senha: str | None = None

    _v_email = field_validator("email")(_email)
    _v_nome = field_validator("nome")(_nome_pessoa)
    _v_senha = field_validator("senha")(_senha)


class AdminSaida(BaseModel):
    """A senha (nem o hash) nunca volta na resposta."""

    model_config = ConfigDict(from_attributes=True)

    cpf: str
    email: str
    nome: str


# ---------- Cliente ----------


class ClienteCriar(BaseModel):
    cpf: str = Field(examples=["111.444.777-35"])
    email: str = Field(examples=["joao@email.com"])
    nome: str = Field(examples=["João da Silva"])
    endereco: str = Field(examples=["Rua Celso Daniel, 12 - Santo André"])
    data_nascimento: date = Field(examples=["1990-05-20"])

    _v_cpf = field_validator("cpf")(_cpf)
    _v_email = field_validator("email")(_email)
    _v_nome = field_validator("nome")(_nome_pessoa)
    _v_endereco = field_validator("endereco")(_endereco)
    _v_nascimento = field_validator("data_nascimento")(_nascimento)


class ClienteAlterar(BaseModel):
    email: str | None = None
    nome: str | None = None
    endereco: str | None = None
    data_nascimento: date | None = None

    _v_email = field_validator("email")(_email)
    _v_nome = field_validator("nome")(_nome_pessoa)
    _v_endereco = field_validator("endereco")(_endereco)
    _v_nascimento = field_validator("data_nascimento")(_nascimento)


class ClienteSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cpf: str
    email: str
    nome: str
    endereco: str
    data_nascimento: date


# ---------- Eletrodoméstico ----------


class EletroCriar(BaseModel):
    nome: str = Field(examples=["Chuveiro elétrico"])
    marca: str = Field(examples=["Lorenzetti"])
    modelo: str = Field(examples=["Acqua Ultra"])
    eficiencia: Eficiencia = Field(examples=["A"])
    potencia_w: float = Field(gt=0, le=50_000, description="Potência em watts", examples=[6800])
    horas_uso_dia: float | None = Field(
        default=None, ge=0, le=24, description="Tempo médio de uso por dia, em horas", examples=[0.5]
    )

    _v_nome = field_validator("nome", "marca", "modelo")(_nome_aparelho)


class EletroAlterar(BaseModel):
    nome: str | None = None
    marca: str | None = None
    modelo: str | None = None
    eficiencia: Eficiencia | None = None
    potencia_w: float | None = Field(default=None, gt=0, le=50_000)
    horas_uso_dia: float | None = Field(default=None, ge=0, le=24)

    _v_nome = field_validator("nome", "marca", "modelo")(_nome_aparelho)


class EletroSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    marca: str
    modelo: str
    eficiencia: str
    potencia_w: float
    horas_uso_dia: float | None
    cliente_cpf: str


# ---------- Consumo ----------


class ConsumoAparelho(BaseModel):
    eletrodomestico_id: int
    nome: str
    modelo: str
    potencia_w: float
    horas_por_dia: float
    dias: int
    tarifa_kwh: float
    consumo_kwh: float
    custo_reais: float


class ConsumoResidencia(BaseModel):
    cliente_cpf: str
    dias: int
    tarifa_kwh: float
    consumo_total_kwh: float
    custo_total_reais: float
    aparelhos: list[ConsumoAparelho] = Field(description="Do maior para o menor custo")
    sem_horas_de_uso: list[int] = Field(
        description="IDs dos aparelhos que ficaram de fora do total porque não têm horas_uso_dia"
    )


class PotenciaEstimada(BaseModel):
    consumo_kwh_mes: float
    horas_por_dia: float
    dias: int
    potencia_w: float
