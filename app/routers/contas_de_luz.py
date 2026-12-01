"""Conta de luz de cada mês: o consumo real comparado com a estimativa dos aparelhos."""

import calendar

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app import calculos, models, schemas
from app.auth import residencia_do_membro, usuario_atual
from app.database import get_db
from app.routers.comum import aplicar_alteracoes, salvar

router = APIRouter(prefix="/residencias", tags=["Consumo"])

MES = Path(pattern=schemas.MES, description="AAAA-MM", examples=["2026-11"])
JA_EXISTE = "Esta casa já tem a conta deste mês. Para corrigir, use PATCH"


def _saida(conta: models.ContaLuz) -> schemas.ContaLuzSaida:
    """Compara com os aparelhos cadastrados hoje, ligados pelo número de dias daquele mês."""
    ano, mes = map(int, conta.mes.split("-"))
    dias = calendar.monthrange(ano, mes)[1]
    estimado = sum(
        calculos.consumo_kwh(e.potencia_w, e.horas_uso_dia, dias)
        for e in conta.residencia.eletrodomesticos
        if e.horas_uso_dia is not None
    )
    diferenca = conta.kwh - estimado
    return schemas.ContaLuzSaida(
        mes=conta.mes,
        dias=dias,
        kwh=conta.kwh,
        valor_reais=conta.valor_reais,
        tarifa_paga_kwh=round(conta.valor_reais / conta.kwh, 4) if conta.valor_reais is not None else None,
        estimado_kwh=round(estimado, 2),
        diferenca_kwh=round(diferenca, 2),
        diferenca_pct=round(diferenca / conta.kwh * 100, 1),
    )


def _conta_do_mes(residencia: models.Residencia, mes: str) -> models.ContaLuz:
    for conta in residencia.contas_luz:
        if conta.mes == mes:
            return conta
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conta de luz não encontrada")


@router.get(
    "/{residencia_id}/contas-de-luz",
    response_model=list[schemas.ContaLuzSaida],
    summary="Contas de luz da casa comparadas com a estimativa",
)
def listar_contas_de_luz(
    residencia_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    """Do mês mais recente para o mais antigo. A estimativa usa os aparelhos cadastrados hoje:
    se a diferença for grande, falta aparelho ou as horas de uso estão abaixo do real."""
    residencia = residencia_do_membro(db, residencia_id, usuario)
    return [_saida(c) for c in sorted(residencia.contas_luz, key=lambda c: c.mes, reverse=True)]


@router.post(
    "/{residencia_id}/contas-de-luz",
    response_model=schemas.ContaLuzSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Registra a conta de luz de um mês",
)
def registrar_conta_de_luz(
    residencia_id: int,
    dados: schemas.ContaLuzCriar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Qualquer membro da família pode registrar. Uma conta por mês."""
    residencia_do_membro(db, residencia_id, usuario)
    conta = models.ContaLuz(**dados.model_dump(), residencia_id=residencia_id)
    db.add(conta)
    salvar(db, JA_EXISTE)
    db.refresh(conta)
    return _saida(conta)


@router.patch(
    "/{residencia_id}/contas-de-luz/{mes}",
    response_model=schemas.ContaLuzSaida,
    summary="Corrige a conta de luz de um mês",
)
def alterar_conta_de_luz(
    residencia_id: int,
    dados: schemas.ContaLuzAlterar,
    mes: str = MES,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Envie só o que mudou. valor_reais aceita null para apagar o valor."""
    conta = _conta_do_mes(residencia_do_membro(db, residencia_id, usuario), mes)
    opcionais = frozenset({"valor_reais"})
    aplicar_alteracoes(conta, dados.model_dump(exclude_unset=True), campos_opcionais=opcionais)
    db.commit()
    return _saida(conta)


@router.delete(
    "/{residencia_id}/contas-de-luz/{mes}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui a conta de luz de um mês",
)
def excluir_conta_de_luz(
    residencia_id: int,
    mes: str = MES,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    conta = _conta_do_mes(residencia_do_membro(db, residencia_id, usuario), mes)
    db.delete(conta)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
