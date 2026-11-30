"""Funções usadas por mais de um router."""

from dataclasses import dataclass

from fastapi import HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import calculos, config, models, tarifas

TARIFA = Query(None, ge=0, description="R$ por kWh. Se vazio, usa a tarifa da distribuidora da casa")
BANDEIRA = Query(None, description="Bandeira do mês. Se vazio, usa a do .env (padrão: verde)")


@dataclass
class Tarifa:
    base: float  # R$/kWh da distribuidora
    origem: str  # informada, distribuidora, estado ou padrao
    bandeira: str
    adicional: float  # R$/kWh somado pela bandeira
    final: float  # base + adicional, usada no custo


def tarifa_do_pedido(tarifa: float | None, bandeira: str | None, casa: models.Residencia) -> Tarifa:
    """A tarifa informada na consulta vence; sem ela, vale a tarifa padrão da casa."""
    if tarifa is not None:
        base, origem = tarifa, "informada"
    else:
        da_casa = tarifas.da_casa(casa.uf, casa.distribuidora_id)
        base, origem = da_casa.valor, da_casa.origem
    bandeira = bandeira or config.BANDEIRA_PADRAO
    adicional = config.BANDEIRAS[bandeira]
    return Tarifa(base, origem, bandeira, adicional, calculos.tarifa_com_bandeira(base, adicional))


def salvar(db: Session, mensagem_conflito: str) -> None:
    """Confirma a transação. Violação de chave única vira 409 em vez de erro 500."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mensagem_conflito) from None


def aplicar_alteracoes(objeto, dados: dict, campos_opcionais: frozenset[str] = frozenset()) -> None:
    """Copia só os campos enviados no PATCH. Campos obrigatórios não aceitam null."""
    for campo, valor in dados.items():
        if valor is None and campo not in campos_opcionais:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"O campo '{campo}' não pode ser nulo",
            )
        setattr(objeto, campo, valor)


def passar_residencias_adiante(db: Session, conta: models.Usuario) -> None:
    """Antes de excluir uma conta: cada casa de que ela é dona passa para o membro
    que está na família há mais tempo. Casa sem outros membros é excluída."""
    casas = db.scalars(select(models.Residencia).where(models.Residencia.dono_id == conta.id)).all()
    for casa in casas:
        outros = sorted(
            (m for m in casa.membros if m.usuario_id != conta.id),
            key=lambda m: (m.entrou_em, m.usuario_id),
        )
        if outros:
            casa.dono_id = outros[0].usuario_id
        else:
            db.delete(casa)
    db.flush()


def garante_outro_admin(db: Session, conta: models.Usuario) -> None:
    """Impede bloquear ou excluir o último administrador ativo."""
    if not conta.is_admin:
        return
    admins_ativos = db.scalar(
        select(func.count())
        .select_from(models.Usuario)
        .where(models.Usuario.papel == models.PAPEL_ADMIN, models.Usuario.ativo.is_(True))
    )
    if admins_ativos <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O sistema precisa de pelo menos um administrador ativo",
        )
