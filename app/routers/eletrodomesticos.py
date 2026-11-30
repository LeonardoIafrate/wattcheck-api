from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import calculos, models, schemas
from app.auth import usuario_atual
from app.database import get_db
from app.routers.comum import BANDEIRA, TARIFA, aplicar_alteracoes, salvar, tarifa_do_pedido

router = APIRouter(prefix="/eletrodomesticos")


def _buscar(db: Session, eletro_id: int, usuario: models.Usuario) -> models.Eletrodomestico:
    """Só membros da casa enxergam o aparelho. Para os outros, ele não existe."""
    eletro = db.get(models.Eletrodomestico, eletro_id)
    if eletro is None or db.get(models.Membro, (eletro.residencia_id, usuario.id)) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Eletrodoméstico não encontrado")
    return eletro


@router.get(
    "/{eletro_id}",
    response_model=schemas.EletroSaida,
    summary="Busca um eletrodoméstico",
    tags=["Eletrodomésticos"],
)
def buscar_eletrodomestico(
    eletro_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    return _buscar(db, eletro_id, usuario)


@router.patch(
    "/{eletro_id}",
    response_model=schemas.EletroSaida,
    summary="Altera um eletrodoméstico",
    tags=["Eletrodomésticos"],
)
def alterar_eletrodomestico(
    eletro_id: int,
    dados: schemas.EletroAlterar,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    eletro = _buscar(db, eletro_id, usuario)
    aplicar_alteracoes(
        eletro, dados.model_dump(exclude_unset=True), campos_opcionais=frozenset({"horas_uso_dia"})
    )
    salvar(db, "Esta residência já tem um eletrodoméstico com este modelo")
    return eletro


@router.delete(
    "/{eletro_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui um eletrodoméstico",
    tags=["Eletrodomésticos"],
)
def excluir_eletrodomestico(
    eletro_id: int, usuario: models.Usuario = Depends(usuario_atual), db: Session = Depends(get_db)
):
    db.delete(_buscar(db, eletro_id, usuario))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{eletro_id}/consumo",
    response_model=schemas.ConsumoAparelho,
    tags=["Consumo"],
    summary="Consumo e custo de um aparelho",
)
def consumo_do_aparelho(
    eletro_id: int,
    horas: int | None = Query(
        None, ge=0, le=24, description="Horas de uso por dia. Se vazio, usa horas_uso_dia do aparelho"
    ),
    minutos: int = Query(0, ge=0, le=59),
    dias: int = Query(1, ge=1, le=366, description="1 para consumo diário, 30 para mensal"),
    tarifa: float | None = TARIFA,
    bandeira: schemas.Bandeira | None = BANDEIRA,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Calcula o consumo em kWh e o custo em reais de um aparelho no período escolhido."""
    eletro = _buscar(db, eletro_id, usuario)

    if horas is not None:
        try:
            horas_por_dia = calculos.horas_totais(horas, minutos)
        except ValueError as erro:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(erro)) from erro
    elif eletro.horas_uso_dia is not None:
        horas_por_dia = eletro.horas_uso_dia
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Informe 'horas' ou cadastre horas_uso_dia no aparelho",
        )

    t = tarifa_do_pedido(tarifa, bandeira, eletro.residencia)
    kwh = calculos.consumo_kwh(eletro.potencia_w, horas_por_dia, dias)
    return schemas.ConsumoAparelho(
        eletrodomestico_id=eletro.id,
        nome=eletro.nome,
        marca=eletro.marca,
        modelo=eletro.modelo,
        eficiencia=eletro.eficiencia,
        potencia_w=eletro.potencia_w,
        horas_por_dia=round(horas_por_dia, 4),
        dias=dias,
        tarifa_kwh=t.base,
        tarifa_origem=t.origem,
        bandeira=t.bandeira,
        adicional_bandeira_kwh=t.adicional,
        consumo_kwh=round(kwh, 2),
        custo_reais=round(calculos.custo_reais(kwh, t.final), 2),
    )
