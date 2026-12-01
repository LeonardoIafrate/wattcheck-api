"""Família da casa: membros e convites enviados pelo dono."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import residencia_do_dono, residencia_do_membro, usuario_atual
from app.database import get_db
from app.routers.convites import convite_saida

router = APIRouter(prefix="/residencias")

RESIDENCIAS = ["Residências e família"]

# ---------- Membros ----------


@router.get(
    "/{residencia_id}/membros",
    response_model=list[schemas.MembroSaida],
    summary="Lista quem faz parte da família",
    tags=RESIDENCIAS,
)
def listar_membros(
    residencia_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    """Mostra só o nome de cada membro. CPF, e-mail e data de nascimento não aparecem."""
    residencia = residencia_do_membro(db, residencia_id, usuario)
    vinculos = sorted(residencia.membros, key=lambda m: (m.usuario_id != residencia.dono_id, m.usuario.nome))
    return [
        schemas.MembroSaida(
            usuario_id=m.usuario_id, nome=m.usuario.nome, dono=m.usuario_id == residencia.dono_id
        )
        for m in vinculos
    ]


@router.delete(
    "/{residencia_id}/membros/{usuario_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sai da família ou remove um membro",
    tags=RESIDENCIAS,
)
def remover_membro(
    residencia_id: int,
    usuario_id: int,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Qualquer membro pode sair (use o próprio id). Só o dono remove outras pessoas.
    O dono não sai da própria residência: antes, passe a casa para outro membro."""
    residencia = residencia_do_membro(db, residencia_id, usuario)
    if usuario_id != usuario.id and residencia.dono_id != usuario.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Apenas o dono pode remover membros"
        )
    if usuario_id == residencia.dono_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O dono não pode sair da própria residência. Passe a casa para outro membro antes.",
        )
    vinculo = db.get(models.Membro, (residencia_id, usuario_id))
    if vinculo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membro não encontrado")
    db.delete(vinculo)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Convites ----------


@router.post(
    "/{residencia_id}/convites",
    response_model=schemas.ConviteSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Convida alguém para a família (só o dono)",
    tags=RESIDENCIAS,
)
def convidar(
    residencia_id: int,
    dados: schemas.ConviteCriar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """A pessoa precisa ter uma conta. Ela só entra na família depois de aceitar o convite."""
    residencia = residencia_do_dono(db, residencia_id, usuario)
    convidado = db.scalar(select(models.Usuario).where(models.Usuario.email == dados.email))
    if convidado is None or not convidado.ativo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Nenhuma conta ativa com este e-mail"
        )
    if db.get(models.Membro, (residencia_id, convidado.id)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Esta pessoa já faz parte da família"
        )
    pendente = db.scalar(
        select(models.Convite).where(
            models.Convite.residencia_id == residencia_id,
            models.Convite.convidado_id == convidado.id,
            models.Convite.status == models.CONVITE_PENDENTE,
        )
    )
    if pendente is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Já existe um convite pendente para esta pessoa"
        )

    convite = models.Convite(residencia=residencia, convidado=convidado, criado_em=datetime.now())
    db.add(convite)
    db.commit()
    return convite_saida(convite)


@router.get(
    "/{residencia_id}/convites",
    response_model=list[schemas.ConviteSaida],
    summary="Lista os convites enviados (só o dono)",
    tags=RESIDENCIAS,
)
def listar_convites_enviados(
    residencia_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    residencia = residencia_do_dono(db, residencia_id, usuario)
    return [convite_saida(c) for c in sorted(residencia.convites, key=lambda c: c.id)]
