from fastapi import APIRouter, Query

from app import calculos, schemas

router = APIRouter(prefix="/calculos", tags=["Consumo"])


@router.get(
    "/potencia", response_model=schemas.PotenciaEstimada, summary="Estima a potência pelo consumo mensal"
)
def estimar_potencia(
    consumo_kwh_mes: float = Query(gt=0, description="Consumo mensal da etiqueta do aparelho (kWh/mês)"),
    horas_por_dia: float = Query(gt=0, le=24, description="Quantas horas por dia o aparelho fica ligado"),
    dias: int = Query(30, ge=1, le=31),
):
    """Estima a potência em watts quando o aparelho só informa o consumo mensal."""
    potencia = calculos.potencia_por_consumo(consumo_kwh_mes, horas_por_dia, dias)
    return schemas.PotenciaEstimada(
        consumo_kwh_mes=consumo_kwh_mes, horas_por_dia=horas_por_dia, dias=dias, potencia_w=round(potencia, 2)
    )
