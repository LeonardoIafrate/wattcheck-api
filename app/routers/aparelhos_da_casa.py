"""Eletrodomésticos de uma residência: lista com busca e ordenação, cadastro e consumo total."""

import unicodedata
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app import calculos, models, schemas
from app.auth import residencia_do_membro, usuario_atual
from app.database import get_db
from app.routers.comum import BANDEIRA, TARIFA, salvar, tarifa_do_pedido
from app.validacao import EFICIENCIAS

router = APIRouter(prefix="/residencias")


# ---------- Eletrodomésticos da residência ----------


BUSCA = Query(None, max_length=60, description="Parte do nome, da marca ou do modelo (sem ligar para acento)")
DIRECAO = Query(None, description="Se vazio: consumo e uso do maior para o menor; o resto em ordem crescente")
Ordem = Literal["cadastro", "nome", "uso", "selo", "consumo"]
AJUDA_ORDEM = "uso = horas por dia; consumo = kWh gastos, o mesmo que R$/mês e o peso na conta"


@router.get(
    "/{residencia_id}/eletrodomesticos",
    response_model=list[schemas.EletroSaida],
    summary="Lista os eletrodomésticos da casa",
    tags=["Eletrodomésticos"],
)
def listar_eletrodomesticos(
    residencia_id: int,
    busca: str | None = BUSCA,
    ordem: Ordem = Query("cadastro", description=AJUDA_ORDEM),
    direcao: Literal["asc", "desc"] | None = DIRECAO,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Lista os aparelhos da casa, com busca e ordenação.

    O selo vai do mais eficiente (A+++) ao menos eficiente (G) na ordem crescente.
    Aparelhos sem horas de uso ficam sempre no fim quando a ordem é por uso ou consumo."""
    residencia = residencia_do_membro(db, residencia_id, usuario)
    return filtrar_e_ordenar(residencia.eletrodomesticos, busca, ordem, direcao)


def filtrar_e_ordenar(
    aparelhos: list[models.Eletrodomestico], busca: str | None, ordem: str, direcao: str | None
) -> list[models.Eletrodomestico]:
    if busca and busca.strip():
        termo = _sem_acento(busca)
        aparelhos = [
            a for a in aparelhos if any(termo in _sem_acento(campo) for campo in (a.nome, a.marca, a.modelo))
        ]
    if direcao is None:
        direcao = "desc" if ordem in ("uso", "consumo") else "asc"
    return ordenar_aparelhos(list(aparelhos), ordem, direcao == "desc")


def _sem_acento(texto: str) -> str:
    """Minúsculas e sem acento, para "geladeira" achar "Geladeira" e "maquina" achar "Máquina"."""
    decomposto = unicodedata.normalize("NFD", texto.strip().lower())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def ordenar_aparelhos(
    aparelhos: list[models.Eletrodomestico], ordem: str, decrescente: bool
) -> list[models.Eletrodomestico]:
    if ordem == "cadastro":
        return sorted(aparelhos, key=lambda a: a.id, reverse=decrescente)
    if ordem == "nome":
        return sorted(aparelhos, key=lambda a: (_sem_acento(a.nome), a.id), reverse=decrescente)
    if ordem == "selo":
        return sorted(aparelhos, key=lambda a: (EFICIENCIAS.index(a.eficiencia), a.id), reverse=decrescente)

    # uso e consumo: quem não tem horas de uso não entra na ordenação e vai para o fim
    def valor(a: models.Eletrodomestico) -> float:
        return a.horas_uso_dia if ordem == "uso" else calculos.consumo_kwh(a.potencia_w, a.horas_uso_dia, 1)

    com_horas = [a for a in aparelhos if a.horas_uso_dia is not None]
    sem_horas = [a for a in aparelhos if a.horas_uso_dia is None]
    com_horas.sort(key=lambda a: (-valor(a) if decrescente else valor(a), a.id))
    return com_horas + sem_horas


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
    tarifa: float | None = TARIFA,
    bandeira: schemas.Bandeira | None = BANDEIRA,
    busca: str | None = BUSCA,
    ordem: Ordem = Query("consumo", description=AJUDA_ORDEM),
    direcao: Literal["asc", "desc"] | None = DIRECAO,
    usuario: models.Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Soma o consumo de todos os aparelhos da casa que têm horas de uso cadastradas
    e mostra quanto cada um pesa na conta.

    A busca e a ordem mudam só a lista de aparelhos: os totais são sempre da casa inteira."""
    residencia = residencia_do_membro(db, residencia_id, usuario)
    t = tarifa_do_pedido(tarifa, bandeira, residencia)

    def linha(eletro: models.Eletrodomestico) -> schemas.ConsumoAparelho:
        kwh = calculos.consumo_kwh(eletro.potencia_w, eletro.horas_uso_dia, dias)
        return schemas.ConsumoAparelho(
            eletrodomestico_id=eletro.id,
            nome=eletro.nome,
            marca=eletro.marca,
            modelo=eletro.modelo,
            eficiencia=eletro.eficiencia,
            potencia_w=eletro.potencia_w,
            horas_por_dia=eletro.horas_uso_dia,
            dias=dias,
            tarifa_kwh=t.base,
            tarifa_origem=t.origem,
            bandeira=t.bandeira,
            adicional_bandeira_kwh=t.adicional,
            consumo_kwh=round(kwh, 2),
            custo_reais=round(calculos.custo_reais(kwh, t.final), 2),
        )

    com_horas = [e for e in residencia.eletrodomesticos if e.horas_uso_dia is not None]
    todos = [linha(e) for e in com_horas]
    aparelhos = [linha(e) for e in filtrar_e_ordenar(com_horas, busca, ordem, direcao)]
    sem_horas = sorted(e.id for e in residencia.eletrodomesticos if e.horas_uso_dia is None)
    total_kwh = sum(a.consumo_kwh for a in todos)

    return schemas.ConsumoResidencia(
        residencia_id=residencia_id,
        dias=dias,
        tarifa_kwh=t.base,
        tarifa_origem=t.origem,
        bandeira=t.bandeira,
        adicional_bandeira_kwh=t.adicional,
        consumo_total_kwh=round(total_kwh, 2),
        custo_total_reais=round(sum(a.custo_reais for a in todos), 2),
        custo_bandeira_reais=round(calculos.custo_reais(total_kwh, t.adicional), 2),
        aparelhos=aparelhos,
        sem_horas_de_uso=sem_horas,
    )
