"""Residências: criar, ver, alterar, excluir e passar para outro dono."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas, tarifas
from app.auth import residencia_do_dono, residencia_do_membro, usuario_atual
from app.database import get_db
from app.routers.comum import aplicar_alteracoes

router = APIRouter(prefix="/residencias")

RESIDENCIAS = ["Residências e família"]


def _saida(residencia: models.Residencia, usuario: models.Usuario) -> schemas.ResidenciaSaida:
    tarifa = tarifas.da_casa(residencia.uf, residencia.distribuidora_id)
    return schemas.ResidenciaSaida(
        id=residencia.id,
        nome=residencia.nome,
        endereco=residencia.endereco,
        uf=residencia.uf,
        distribuidora_id=residencia.distribuidora_id,
        distribuidora_nome=tarifa.distribuidora.nome if tarifa.distribuidora else None,
        tarifa_kwh=tarifa.valor,
        tarifa_origem=tarifa.origem,
        sou_dono=residencia.dono_id == usuario.id,
    )


def _confere_distribuidora(uf: str | None, distribuidora_id: str | None) -> None:
    distribuidora = tarifas.buscar(distribuidora_id) if distribuidora_id else None
    if distribuidora and uf not in distribuidora.ufs:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{distribuidora.nome} não atende {uf}. Veja as opções em /tarifas?uf={uf}",
        )


# ---------- Residência ----------


@router.post(
    "",
    response_model=schemas.ResidenciaSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Cria uma residência (você vira o dono)",
    tags=RESIDENCIAS,
)
def criar_residencia(
    dados: schemas.ResidenciaCriar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    _confere_distribuidora(dados.uf, dados.distribuidora_id)
    residencia = models.Residencia(**dados.model_dump(), dono_id=usuario.id)
    residencia.membros.append(models.Membro(usuario_id=usuario.id, entrou_em=datetime.now()))
    db.add(residencia)
    db.commit()
    return _saida(residencia, usuario)


@router.get(
    "", response_model=list[schemas.ResidenciaSaida], summary="Lista as minhas residências", tags=RESIDENCIAS
)
def listar_residencias(usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """As casas de que você é dono e as famílias em que você entrou."""
    consulta = (
        select(models.Residencia)
        .join(models.Membro)
        .where(models.Membro.usuario_id == usuario.id)
        .order_by(models.Residencia.id)
    )
    return [_saida(r, usuario) for r in db.scalars(consulta)]


@router.get(
    "/{residencia_id}",
    response_model=schemas.ResidenciaSaida,
    summary="Mostra uma residência",
    tags=RESIDENCIAS,
)
def buscar_residencia(
    residencia_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    return _saida(residencia_do_membro(db, residencia_id, usuario), usuario)


@router.patch(
    "/{residencia_id}",
    response_model=schemas.ResidenciaSaida,
    summary="Altera nome, endereço, estado ou distribuidora (só o dono)",
    tags=RESIDENCIAS,
)
def alterar_residencia(
    residencia_id: int,
    dados: schemas.ResidenciaAlterar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Ao mudar de estado sem dizer a distribuidora, a escolhida antes é esquecida
    se não atender o estado novo: a casa passa a usar a principal do estado."""
    residencia = residencia_do_dono(db, residencia_id, usuario)
    novos = dados.model_dump(exclude_unset=True)
    aplicar_alteracoes(residencia, novos, campos_opcionais=frozenset({"distribuidora_id"}))
    if "uf" in novos and "distribuidora_id" not in novos:
        atual = tarifas.buscar(residencia.distribuidora_id) if residencia.distribuidora_id else None
        if atual and residencia.uf not in atual.ufs:
            residencia.distribuidora_id = None
    _confere_distribuidora(residencia.uf, residencia.distribuidora_id)
    db.commit()
    return _saida(residencia, usuario)


@router.delete(
    "/{residencia_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui a residência e os aparelhos (só o dono)",
    tags=RESIDENCIAS,
)
def excluir_residencia(
    residencia_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    db.delete(residencia_do_dono(db, residencia_id, usuario))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/{residencia_id}/dono",
    response_model=schemas.ResidenciaSaida,
    summary="Passa a casa para outro membro (só o dono)",
    tags=RESIDENCIAS,
)
def passar_casa(
    residencia_id: int,
    dados: schemas.NovoDono,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """O novo dono precisa já fazer parte da família. Quem passou a casa continua
    como membro e pode sair depois, se quiser."""
    residencia = residencia_do_dono(db, residencia_id, usuario)
    if dados.usuario_id == usuario.id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Você já é o dono desta casa")
    vinculo = db.get(models.Membro, (residencia_id, dados.usuario_id))
    if vinculo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Esta pessoa não faz parte da família"
        )
    if not vinculo.usuario.ativo:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Esta conta está bloqueada")
    residencia.dono_id = dados.usuario_id
    db.commit()
    return _saida(residencia, usuario)
