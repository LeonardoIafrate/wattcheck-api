from fastapi import APIRouter, HTTPException, Query, status

from app import schemas, tarifas

router = APIRouter(prefix="/tarifas", tags=["Consumo"])


@router.get("", response_model=schemas.TarifasDoEstado, summary="Distribuidoras e tarifas de um estado")
def tarifas_do_estado(uf: str = Query(description="Sigla do estado", examples=["SP"])):
    """Lista as distribuidoras que atendem o estado, com a tarifa residencial de cada uma.
    A principal vem primeiro: é a que a casa usa quando não escolhe outra. Não precisa de login."""
    uf = uf.strip().upper()
    if uf not in tarifas.UFS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="UF inválida")
    chefe = tarifas.principal(uf)
    return schemas.TarifasDoEstado(
        uf=uf,
        atualizado_em=tarifas.atualizado_em(),
        distribuidoras=[
            schemas.DistribuidoraSaida(
                id=d.id,
                nome=d.nome,
                ufs=list(d.ufs),
                tarifa_kwh=d.tarifa_kwh,
                vigente_ate=d.vigente_ate,
                principal=d == chefe,
            )
            for d in tarifas.do_estado(uf)
        ],
    )
