from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import calculos, config, models, schemas
from app.database import get_db
from app.routers.comum import aplicar_alteracoes, cpf_da_rota, salvar

router = APIRouter(prefix="/clientes")
CLIENTES = ["Clientes"]


def buscar_cliente_ou_404(db: Session, cpf: str) -> models.Cliente:
    cliente = db.get(models.Cliente, cpf)
    if cliente is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente não encontrado")
    return cliente


@router.post(
    "",
    response_model=schemas.ClienteSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um cliente",
    tags=CLIENTES,
)
def cadastrar_cliente(dados: schemas.ClienteCriar, db: Session = Depends(get_db)):
    cliente = models.Cliente(**dados.model_dump())
    db.add(cliente)
    salvar(db, "Já existe um cliente com este CPF ou e-mail")
    return cliente


@router.get("/{cpf}", response_model=schemas.ClienteSaida, summary="Busca um cliente pelo CPF", tags=CLIENTES)
def buscar_cliente(cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)):
    return buscar_cliente_ou_404(db, cpf)


@router.patch(
    "/{cpf}", response_model=schemas.ClienteSaida, summary="Altera os dados de um cliente", tags=CLIENTES
)
def alterar_cliente(
    dados: schemas.ClienteAlterar, cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)
):
    cliente = buscar_cliente_ou_404(db, cpf)
    aplicar_alteracoes(cliente, dados.model_dump(exclude_unset=True))
    salvar(db, "Já existe um cliente com este e-mail")
    return cliente


@router.delete(
    "/{cpf}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui um cliente e seus aparelhos",
    tags=CLIENTES,
)
def excluir_cliente(cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)):
    """Exclui o cliente e, junto, todos os eletrodomésticos dele."""
    db.delete(buscar_cliente_ou_404(db, cpf))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{cpf}/eletrodomesticos",
    response_model=list[schemas.EletroSaida],
    tags=["Eletrodomésticos"],
    summary="Lista os eletrodomésticos do cliente",
)
def listar_eletrodomesticos(cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)):
    buscar_cliente_ou_404(db, cpf)
    consulta = (
        select(models.Eletrodomestico)
        .where(models.Eletrodomestico.cliente_cpf == cpf)
        .order_by(models.Eletrodomestico.id)
    )
    return db.scalars(consulta).all()


@router.post(
    "/{cpf}/eletrodomesticos",
    response_model=schemas.EletroSaida,
    status_code=status.HTTP_201_CREATED,
    tags=["Eletrodomésticos"],
    summary="Cadastra um eletrodoméstico para o cliente",
)
def cadastrar_eletrodomestico(
    dados: schemas.EletroCriar, cpf: str = Depends(cpf_da_rota), db: Session = Depends(get_db)
):
    buscar_cliente_ou_404(db, cpf)
    eletro = models.Eletrodomestico(**dados.model_dump(), cliente_cpf=cpf)
    db.add(eletro)
    salvar(db, "Este cliente já tem um eletrodoméstico com este modelo")
    return eletro


@router.get(
    "/{cpf}/consumo",
    response_model=schemas.ConsumoResidencia,
    tags=["Consumo"],
    summary="Consumo e custo total da casa",
)
def consumo_da_residencia(
    cpf: str = Depends(cpf_da_rota),
    dias: int = Query(30, ge=1, le=366, description="Período do cálculo em dias"),
    tarifa: float | None = Query(None, ge=0, description="R$ por kWh. Se vazio, usa a tarifa padrão"),
    db: Session = Depends(get_db),
):
    """Soma o consumo de todos os aparelhos do cliente que têm horas de uso cadastradas
    e mostra quais pesam mais na conta."""
    cliente = buscar_cliente_ou_404(db, cpf)
    tarifa_kwh = config.TARIFA_KWH if tarifa is None else tarifa

    aparelhos, sem_horas = [], []
    for eletro in cliente.eletrodomesticos:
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

    total_kwh = sum(a.consumo_kwh for a in aparelhos)
    return schemas.ConsumoResidencia(
        cliente_cpf=cpf,
        dias=dias,
        tarifa_kwh=tarifa_kwh,
        consumo_total_kwh=round(total_kwh, 2),
        custo_total_reais=round(sum(a.custo_reais for a in aparelhos), 2),
        aparelhos=aparelhos,
        sem_horas_de_uso=sem_horas,
    )
