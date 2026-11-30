from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import usuario_atual
from app.database import get_db

router = APIRouter(prefix="/convites", tags=["Convites"])


def convite_saida(convite: models.Convite) -> schemas.ConviteSaida:
    return schemas.ConviteSaida(
        id=convite.id,
        residencia_id=convite.residencia_id,
        residencia_nome=convite.residencia.nome,
        convidado_nome=convite.convidado.nome,
        status=convite.status,
        criado_em=convite.criado_em,
        respondido_em=convite.respondido_em,
    )


def _convite_pendente(db: Session, convite_id: int) -> models.Convite:
    convite = db.get(models.Convite, convite_id)
    if convite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Convite não encontrado")
    return convite


def _so_pendente(convite: models.Convite) -> None:
    if convite.status != models.CONVITE_PENDENTE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Este convite já foi {convite.status}"
        )


def _do_convidado(db: Session, convite_id: int, usuario: models.Usuario) -> models.Convite:
    convite = _convite_pendente(db, convite_id)
    if convite.convidado_id != usuario.id:
        # Para quem não foi convidado, o convite simplesmente não existe.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Convite não encontrado")
    _so_pendente(convite)
    return convite


@router.get("", response_model=list[schemas.ConviteSaida], summary="Lista os convites que recebi")
def meus_convites(
    apenas_pendentes: bool = True,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    consulta = select(models.Convite).where(models.Convite.convidado_id == usuario.id)
    if apenas_pendentes:
        consulta = consulta.where(models.Convite.status == models.CONVITE_PENDENTE)
    return [convite_saida(c) for c in db.scalars(consulta.order_by(models.Convite.id))]


@router.post("/{convite_id}/aceitar", response_model=schemas.ConviteSaida, summary="Aceita um convite")
def aceitar(convite_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Ao aceitar, você passa a ver e editar o endereço e os aparelhos da casa."""
    convite = _do_convidado(db, convite_id, usuario)
    convite.status = models.CONVITE_ACEITO
    convite.respondido_em = datetime.now()
    if db.get(models.Membro, (convite.residencia_id, usuario.id)) is None:
        vinculo = models.Membro(residencia_id=convite.residencia_id, usuario_id=usuario.id)
        vinculo.entrou_em = datetime.now()
        db.add(vinculo)
    db.commit()
    return convite_saida(convite)


@router.post("/{convite_id}/recusar", response_model=schemas.ConviteSaida, summary="Recusa um convite")
def recusar(convite_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    convite = _do_convidado(db, convite_id, usuario)
    convite.status = models.CONVITE_RECUSADO
    convite.respondido_em = datetime.now()
    db.commit()
    return convite_saida(convite)


@router.delete(
    "/{convite_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Cancela um convite enviado (só o dono)"
)
def cancelar(
    convite_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    convite = _convite_pendente(db, convite_id)
    if convite.residencia.dono_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Convite não encontrado")
    _so_pendente(convite)
    convite.status = models.CONVITE_CANCELADO
    convite.respondido_em = datetime.now()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
