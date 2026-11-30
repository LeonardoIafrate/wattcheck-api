import unicodedata
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import calculos, models, schemas, tarifas
from app.auth import residencia_do_dono, residencia_do_membro, usuario_atual
from app.database import get_db
from app.routers.comum import BANDEIRA, TARIFA, aplicar_alteracoes, salvar, tarifa_do_pedido
from app.routers.convites import convite_saida
from app.validacao import EFICIENCIAS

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
