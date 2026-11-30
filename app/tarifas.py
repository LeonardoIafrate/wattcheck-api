"""Tarifas residenciais por distribuidora, lidas de app/dados/tarifas.json.

O arquivo vem dos dados abertos da ANEEL e é atualizado com `python -m scripts.atualizar_tarifas`.
Cada estado tem uma distribuidora principal (a de mais clientes), usada quando a casa não diz qual é a sua."""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from app import config

ARQUIVO = Path(__file__).parent / "dados" / "tarifas.json"

UFS = (
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA",
    "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
)  # fmt: skip


@dataclass(frozen=True)
class Distribuidora:
    id: str
    nome: str
    ufs: tuple[str, ...]
    tarifa_kwh: float
    vigente_ate: str


@dataclass(frozen=True)
class TarifaDaCasa:
    valor: float
    origem: str  # "distribuidora", "estado" ou "padrao"
    distribuidora: Distribuidora | None


@cache
def _dados() -> tuple[dict[str, Distribuidora], dict[str, str], str]:
    bruto = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    distribuidoras = {
        d["id"]: Distribuidora(d["id"], d["nome"], tuple(d["ufs"]), d["tarifa_kwh"], d["vigente_ate"])
        for d in bruto["distribuidoras"]
    }
    return distribuidoras, bruto["principal_por_uf"], bruto["atualizado_em"]


def atualizado_em() -> str:
    return _dados()[2]


def buscar(distribuidora_id: str) -> Distribuidora | None:
    return _dados()[0].get(distribuidora_id)


def principal(uf: str) -> Distribuidora | None:
    distribuidoras, principais, _ = _dados()
    return distribuidoras.get(principais.get(uf, ""))


def do_estado(uf: str) -> list[Distribuidora]:
    """As distribuidoras que atendem o estado: a principal primeiro, depois as outras pelo nome."""
    chefe = principal(uf)
    outras = sorted((d for d in _dados()[0].values() if uf in d.ufs and d != chefe), key=lambda d: d.nome)
    return ([chefe] if chefe else []) + outras


def da_casa(uf: str | None, distribuidora_id: str | None) -> TarifaDaCasa:
    """A distribuidora escolhida; sem ela, a principal do estado; sem estado, a tarifa do .env."""
    escolhida = buscar(distribuidora_id) if distribuidora_id else None
    if escolhida:
        return TarifaDaCasa(escolhida.tarifa_kwh, "distribuidora", escolhida)
    do_uf = principal(uf) if uf else None
    if do_uf:
        return TarifaDaCasa(do_uf.tarifa_kwh, "estado", do_uf)
    return TarifaDaCasa(config.TARIFA_KWH, "padrao", None)
