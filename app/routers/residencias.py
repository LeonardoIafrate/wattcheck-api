from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import calculos, config, models, schemas
from app.auth import residencia_do_dono, residencia_do_membro, usuario_atual
from app.database import get_db
from app.routers.comum import aplicar_alteracoes, salvar
from app.routers.convites import convite_saida

router = APIRouter(prefix="/residencias")

RESIDENCIAS = ["Residências e família"]


def _saida(residencia: models.Residencia, usuario: models.Usuario) -> schemas.ResidenciaSaida:
    return schemas.ResidenciaSaida(
        id=residencia.id,
        nome=residencia.nome,
        endereco=residencia.endereco,
        sou_dono=residencia.dono_id == usuario.id,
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
    residencia = models.Residencia(nome=dados.nome, endereco=dados.endereco, dono_id=usuario.id)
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
    summary="Altera nome ou endereço (só o dono)",
    tags=RESIDENCIAS,
)
def alterar_residencia(
    residencia_id: int,
    dados: schemas.ResidenciaAlterar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    residencia = residencia_do_dono(db, residencia_id, usuario)
    aplicar_alteracoes(residencia, dados.model_dump(exclude_unset=True))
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


# ---------- Eletrodomésticos da residência ----------


@router.get(
    "/{residencia_id}/eletrodomesticos",
    response_model=list[schemas.EletroSaida],
    summary="Lista os eletrodomésticos da casa",
    tags=["Eletrodomésticos"],
)
def listar_eletrodomesticos(
    residencia_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    residencia_do_membro(db, residencia_id, usuario)
    consulta = (
        select(models.Eletrodomestico)
        .where(models.Eletrodomestico.residencia_id == residencia_id)
        .order_by(models.Eletrodomestico.id)
    )
    return db.scalars(consulta).all()


@router.post(
    "/{residencia_id}/eletrodomesticos",
    response_model=schemas.EletroSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um eletrodoméstico na casa",
    tags=["Eletrodomésticos"],
)
def cadastrar_eletrodomestico(
    residencia_id: int,
    dados: schemas.EletroCriar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Qualquer membro da família pode cadastrar."""
    residencia_do_membro(db, residencia_id, usuario)
    eletro = models.Eletrodomestico(**dados.model_dump(), residencia_id=residencia_id)
    db.add(eletro)
    salvar(db, "Esta residência já tem um eletrodoméstico com este modelo")
    return eletro


@router.get(
    "/{residencia_id}/consumo",
    response_model=schemas.ConsumoResidencia,
    summary="Consumo e custo total da casa",
    tags=["Consumo"],
)
def consumo_da_residencia(
    residencia_id: int,
    dias: int = Query(30, ge=1, le=366, description="Período do cálculo em dias"),
    tarifa: float | None = Query(None, ge=0, description="R$ por kWh. Se vazio, usa a tarifa padrão"),
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Soma o consumo de todos os aparelhos da casa que têm horas de uso cadastradas
    e mostra quais pesam mais na conta."""
    residencia = residencia_do_membro(db, residencia_id, usuario)
    tarifa_kwh = config.TARIFA_KWH if tarifa is None else tarifa

    aparelhos, sem_horas = [], []
    for eletro in sorted(residencia.eletrodomesticos, key=lambda e: e.id):
        if eletro.horas_uso_dia is None:
            sem_horas.append(eletro.id)
            continue
        kwh = calculos.consumo_kwh(eletro.potencia_w, eletro.horas_uso_dia, dias)
        aparelhos.append(
            schemas.ConsumoAparelho(
                eletrodomestico_id=eletro.id,
                nome=eletro.nome,
                modelo=eletro.modelo,
                potencia_w=eletro.potencia_w,
                horas_por_dia=eletro.horas_uso_dia,
                dias=dias,
                tarifa_kwh=tarifa_kwh,
                consumo_kwh=round(kwh, 2),
                custo_reais=round(calculos.custo_reais(kwh, tarifa_kwh), 2),
            )
        )
    aparelhos.sort(key=lambda a: a.custo_reais, reverse=True)

    return schemas.ConsumoResidencia(
        residencia_id=residencia_id,
        dias=dias,
        tarifa_kwh=tarifa_kwh,
        consumo_total_kwh=round(sum(a.consumo_kwh for a in aparelhos), 2),
        custo_total_reais=round(sum(a.custo_reais for a in aparelhos), 2),
        aparelhos=aparelhos,
        sem_horas_de_uso=sem_horas,
    )
