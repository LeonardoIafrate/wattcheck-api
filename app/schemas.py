"""Formato dos dados que entram e saem da API (validados pelo Pydantic)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app import tarifas, validacao

Eficiencia = Literal["A+++", "A++", "A+", "A", "B", "C", "D", "E", "F", "G"]
Bandeira = Literal["verde", "amarela", "vermelha1", "vermelha2"]

IDADE_MINIMA = 18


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
    valor = " ".join(valor.split())
    if len(valor) > validacao.NOME_MAX:
        raise ValueError(f"Use no máximo {validacao.NOME_MAX} caracteres (você usou {len(valor)})")
    if not validacao.nome_aparelho_valido(valor):
        raise ValueError("Use letras, números, espaços ou - . / +")
    return valor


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
    if validacao.idade_em(valor, hoje) < IDADE_MINIMA:
        raise ValueError(f"É preciso ter pelo menos {IDADE_MINIMA} anos")
    return valor


def _endereco(valor: str | None) -> str | None:
    if valor is None:
        return None
    valor = " ".join(valor.split())
    if not 5 <= len(valor) <= 150:
        raise ValueError("O endereço precisa ter entre 5 e 150 caracteres")
    return valor


def _uf(valor: str | None) -> str | None:
    if valor is None:
        return None
    valor = valor.strip().upper()
    if valor not in tarifas.UFS:
        raise ValueError("UF inválida: use a sigla do estado, como SP ou RJ")
    return valor


def _distribuidora(valor: str | None) -> str | None:
    if valor is None:
        return None
    if tarifas.buscar(valor) is None:
        raise ValueError("Distribuidora não encontrada: veja os ids em /tarifas?uf=")
    return valor


# ---------- Usuários e login ----------


class UsuarioCriar(BaseModel):
    cpf: str = Field(examples=["111.444.777-35"])
    email: str = Field(examples=["joao@email.com"])
    nome: str = Field(examples=["João da Silva"])
    data_nascimento: date = Field(examples=["1990-05-20"])
    senha: str = Field(examples=["Senha@123"])

    _v_cpf = field_validator("cpf")(_cpf)
    _v_email = field_validator("email")(_email)
    _v_nome = field_validator("nome")(_nome_pessoa)
    _v_nascimento = field_validator("data_nascimento")(_nascimento)
    _v_senha = field_validator("senha")(_senha)


class UsuarioAlterar(BaseModel):
    email: str | None = None
    nome: str | None = None
    data_nascimento: date | None = None

    _v_email = field_validator("email")(_email)
    _v_nome = field_validator("nome")(_nome_pessoa)
    _v_nascimento = field_validator("data_nascimento")(_nascimento)


class TrocarSenha(BaseModel):
    senha_atual: str
    nova_senha: str

    _v_senha = field_validator("nova_senha")(_senha)


class EsqueciSenha(BaseModel):
    email: str = Field(max_length=120, examples=["joao@email.com"])


class RedefinirSenha(BaseModel):
    codigo: str = Field(min_length=20, max_length=100, description="O código que veio no link")
    nova_senha: str

    _v_senha = field_validator("nova_senha")(_senha)


class Mensagem(BaseModel):
    mensagem: str


class UsuarioSaida(BaseModel):
    """Os dados do próprio usuário. A senha (nem o hash) nunca volta na resposta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    cpf: str
    email: str
    nome: str
    data_nascimento: date
    papel: str


class ContaResumo(BaseModel):
    """O que o admin vê de uma conta: o suficiente para gerenciar, sem CPF,
    data de nascimento nem residências."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    papel: str
    ativo: bool


class ContasPagina(BaseModel):
    total: int = Field(description="Quantas contas batem com a busca, somando todas as páginas")
    limit: int
    offset: int
    contas: list[ContaResumo]


class ContaStatus(BaseModel):
    ativo: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Residências, membros e convites ----------


class ResidenciaCriar(BaseModel):
    nome: str = Field(examples=["Casa"])
    endereco: str = Field(examples=["Rua Celso Daniel, 12 - Santo André"])
    uf: str = Field(description="Sigla do estado: define a tarifa padrão da casa", examples=["SP"])
    distribuidora_id: str | None = Field(
        default=None,
        description="Opcional. Sem ela, vale a distribuidora principal do estado (ids em /tarifas?uf=)",
        examples=["enel-distribuicao-sao-paulo"],
    )

    _v_nome = field_validator("nome")(_nome_aparelho)
    _v_endereco = field_validator("endereco")(_endereco)
    _v_uf = field_validator("uf")(_uf)
    _v_distribuidora = field_validator("distribuidora_id")(_distribuidora)


class ResidenciaAlterar(BaseModel):
    nome: str | None = None
    endereco: str | None = None
    uf: str | None = None
    distribuidora_id: str | None = Field(
        default=None, description="Mande null para voltar à distribuidora principal do estado"
    )

    _v_nome = field_validator("nome")(_nome_aparelho)
    _v_endereco = field_validator("endereco")(_endereco)
    _v_uf = field_validator("uf")(_uf)
    _v_distribuidora = field_validator("distribuidora_id")(_distribuidora)


TarifaOrigem = Literal["informada", "distribuidora", "estado", "padrao"]


class ResidenciaSaida(BaseModel):
    id: int
    nome: str
    endereco: str
    uf: str | None
    distribuidora_id: str | None = Field(
        description="A escolhida pela casa; null quando usa a principal do estado"
    )
    distribuidora_nome: str | None = Field(description="A distribuidora cuja tarifa a casa usa")
    tarifa_kwh: float = Field(description="Tarifa padrão da casa em R$/kWh, sem impostos e sem bandeira")
    tarifa_origem: TarifaOrigem
    sou_dono: bool


class DistribuidoraSaida(BaseModel):
    id: str
    nome: str
    ufs: list[str]
    tarifa_kwh: float = Field(description="B1 residencial convencional, TUSD + TE, sem impostos")
    vigente_ate: str
    principal: bool = Field(description="A de mais clientes no estado: usada quando a casa não escolhe")


class TarifasDoEstado(BaseModel):
    uf: str
    atualizado_em: str
    distribuidoras: list[DistribuidoraSaida]


class MembroSaida(BaseModel):
    """Só o nome do membro: CPF, e-mail e nascimento ficam de fora."""

    usuario_id: int
    nome: str
    dono: bool


class NovoDono(BaseModel):
    usuario_id: int = Field(description="Id de um membro da família (veja em /residencias/{id}/membros)")


class ConviteCriar(BaseModel):
    email: str = Field(description="E-mail da pessoa convidada (ela já precisa ter conta)")

    _v_email = field_validator("email")(_email)


class ConviteSaida(BaseModel):
    id: int
    residencia_id: int
    residencia_nome: str
    convidado_nome: str
    status: str
    criado_em: datetime
    respondido_em: datetime | None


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
    residencia_id: int


# ---------- Consumo ----------


class ConsumoAparelho(BaseModel):
    eletrodomestico_id: int
    nome: str
    marca: str
    modelo: str
    eficiencia: str
    potencia_w: float
    horas_por_dia: float
    dias: int
    tarifa_kwh: float = Field(description="Tarifa da distribuidora, sem a bandeira")
    tarifa_origem: TarifaOrigem = Field(
        description="informada (?tarifa=), distribuidora da casa, principal do estado ou padrao do .env"
    )
    bandeira: Bandeira
    adicional_bandeira_kwh: float = Field(description="Quanto a bandeira soma em cada kWh")
    consumo_kwh: float
    custo_reais: float = Field(description="Consumo x (tarifa + adicional da bandeira)")


class ConsumoResidencia(BaseModel):
    residencia_id: int
    dias: int
    tarifa_kwh: float = Field(description="Tarifa da distribuidora, sem a bandeira")
    tarifa_origem: TarifaOrigem
    bandeira: Bandeira
    adicional_bandeira_kwh: float
    consumo_total_kwh: float
    custo_total_reais: float = Field(description="Já com a bandeira")
    custo_bandeira_reais: float = Field(description="Parte do custo total que vem só da bandeira")
    aparelhos: list[ConsumoAparelho] = Field(
        description="Na ordem pedida (padrão: do maior para o menor custo). A busca filtra só esta lista"
    )
    sem_horas_de_uso: list[int] = Field(
        description="IDs dos aparelhos que ficaram de fora do total porque não têm horas_uso_dia"
    )


class PotenciaEstimada(BaseModel):
    consumo_kwh_mes: float
    horas_por_dia: float
    dias: int
    potencia_w: float


# ---------- Conta de luz ----------

MES = r"^\d{4}-(0[1-9]|1[0-2])$"


def _mes_passado(valor: str) -> str:
    if valor > date.today().strftime("%Y-%m"):
        raise ValueError("O mês não pode estar no futuro")
    return valor


class ContaLuzCriar(BaseModel):
    mes: str = Field(pattern=MES, examples=["2026-11"], description="AAAA-MM")
    kwh: float = Field(gt=0, le=100_000, examples=[245], description="O consumo que veio na conta")
    valor_reais: float | None = Field(default=None, ge=0, le=1_000_000, examples=[210.5])

    _v_mes = field_validator("mes")(_mes_passado)


class ContaLuzAlterar(BaseModel):
    kwh: float | None = Field(default=None, gt=0, le=100_000)
    valor_reais: float | None = Field(default=None, ge=0, le=1_000_000)


class ContaLuzSaida(BaseModel):
    mes: str
    dias: int = Field(description="Dias do mês, usados na estimativa")
    kwh: float = Field(description="O consumo que veio na conta")
    valor_reais: float | None
    tarifa_paga_kwh: float | None = Field(
        description="valor_reais / kwh: quanto saiu cada kWh, com impostos e bandeira"
    )
    estimado_kwh: float = Field(description="O que os aparelhos cadastrados hoje somam no mês")
    diferenca_kwh: float = Field(
        description="kwh - estimado_kwh. Positiva: aparelhos faltando ou horas de uso subestimadas"
    )
    diferenca_pct: float = Field(description="A diferença em % do kWh da conta")
