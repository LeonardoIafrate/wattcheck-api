"""Atualiza app/dados/tarifas.json com as tarifas homologadas pela ANEEL.

    python -m scripts.atualizar_tarifas              # baixa o CSV da ANEEL e grava
    python -m scripts.atualizar_tarifas --simular    # só mostra o que mudaria
    python -m scripts.atualizar_tarifas --arquivo tarifas.csv   # usa um CSV já baixado

Usa a tarifa B1 residencial convencional (TUSD + TE, sem impostos) vigente hoje de cada
distribuidora. A ANEEL identifica a distribuidora pela sigla (SigAgente); no tarifas.json, cada
distribuidora lista as siglas dela em "siglas_aneel". As que não forem encontradas são listadas
no fim, para você completar as siglas à mão."""

import argparse
import csv
import io
import json
import re
import tempfile
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path

from app.tarifas import ARQUIVO

URL_ANEEL = (
    "https://dadosabertos.aneel.gov.br/dataset/5a583f3e-1646-4f67-bf0f-69db4203e89e/resource/"
    "fcf2906c-7c32-4b9b-a637-054e7a5234f4/download/tarifas-homologadas-distribuidoras-energia-eletrica.csv"
)

# Os filtros que separam a tarifa residencial comum de todas as outras linhas do CSV
FILTROS = {
    "DscBaseTarifaria": "tarifa de aplicacao",
    "DscSubGrupo": "b1",
    "DscModalidadeTarifaria": "convencional",
    "DscClasse": "residencial",
    "DscSubClasse": "residencial",
    "DscDetalhe": "nao se aplica",
}


def normaliza(texto: str) -> str:
    """Sem acento, minúsculo e só letras e números: "CPFL-Paulista" vira "cpflpaulista"."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", sem_acento.lower())


def _texto(valor: str) -> str:
    return " ".join(normaliza(p) for p in valor.split())


def _numero(valor: str) -> float:
    return float(valor.strip().replace(".", "").replace(",", ".")) if "," in valor else float(valor)


def _data(valor: str) -> date:
    return date.fromisoformat(valor.strip()[:10])


def tarifas_b1(linhas, hoje: date) -> dict[str, tuple[float, str]]:
    """{sigla normalizada: (R$/kWh, vigente até)} com a tarifa vigente hoje de cada distribuidora."""
    melhores: dict[str, tuple[date, float, str]] = {}
    for linha in linhas:
        if any(_texto(linha.get(campo, "")) != valor for campo, valor in FILTROS.items()):
            continue
        inicio, fim = _data(linha["DatInicioVigencia"]), _data(linha["DatFimVigencia"])
        if not inicio <= hoje <= fim:
            continue
        # O CSV traz R$/MWh. Algumas linhas repetem a tarifa por unidade; ficamos com a de MWh.
        if "mwh" not in normaliza(linha.get("DscUnidadeTerciaria", "MWh")):
            continue
        valor = (_numero(linha["VlrTUSD"]) + _numero(linha["VlrTE"])) / 1000
        sigla = normaliza(linha["SigAgente"])
        if sigla not in melhores or inicio > melhores[sigla][0]:
            melhores[sigla] = (inicio, round(valor, 4), fim.isoformat())
    return {sigla: (valor, fim) for sigla, (_, valor, fim) in melhores.items()}


def aplicar(dados: dict, encontradas: dict[str, tuple[float, str]]) -> tuple[list, list, set]:
    """Atualiza o dicionário do tarifas.json. Devolve (mudou, nao_achou, siglas_usadas)."""
    mudou, nao_achou, usadas = [], [], set()
    for d in dados["distribuidoras"]:
        candidatas = [normaliza(s) for s in d.get("siglas_aneel", [])] + [normaliza(d["nome"])]
        sigla = next((s for s in candidatas if s in encontradas), None)
        if sigla is None:
            nao_achou.append(d["nome"])
            continue
        usadas.add(sigla)
        valor, fim = encontradas[sigla]
        if (valor, fim) != (d["tarifa_kwh"], d["vigente_ate"]):
            mudou.append((d["nome"], d["tarifa_kwh"], valor))
            d["tarifa_kwh"], d["vigente_ate"] = valor, fim
    return mudou, nao_achou, usadas


def _ler_csv(caminho: Path):
    bruto = caminho.read_bytes()
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            texto = bruto.decode(codificacao)
            break
        except UnicodeDecodeError:
            continue
    return csv.DictReader(io.StringIO(texto), delimiter=";")


def salvar(dados: dict) -> None:
    linhas = ",\n    ".join(json.dumps(d, ensure_ascii=False) for d in dados["distribuidoras"])
    ARQUIVO.write_text(
        "{\n"
        f'  "fonte": {json.dumps(dados["fonte"], ensure_ascii=False)},\n'
        f'  "atualizado_em": "{dados["atualizado_em"]}",\n'
        f'  "principal_por_uf": {json.dumps(dados["principal_por_uf"])},\n'
        f'  "distribuidoras": [\n    {linhas}\n  ]\n'
        "}\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--arquivo", type=Path, help="CSV da ANEEL já baixado")
    parser.add_argument("--simular", action="store_true", help="mostra as mudanças sem gravar")
    args = parser.parse_args()

    if args.arquivo:
        caminho = args.arquivo
    else:
        print("Baixando o CSV da ANEEL (pode levar alguns minutos)...")
        caminho = Path(tempfile.gettempdir()) / "tarifas-aneel.csv"
        urllib.request.urlretrieve(URL_ANEEL, caminho)

    hoje = date.today()
    encontradas = tarifas_b1(_ler_csv(caminho), hoje)
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    mudou, nao_achou, usadas = aplicar(dados, encontradas)

    for nome, antes, depois in mudou:
        print(f"  {nome}: R$ {antes:.4f} -> R$ {depois:.4f}")
    print(
        f"{len(mudou)} tarifas mudaram; {len(dados['distribuidoras']) - len(nao_achou)} encontradas na ANEEL."
    )
    if nao_achou:
        print('\nSem correspondência na ANEEL (complete "siglas_aneel" no tarifas.json):')
        print("  " + ", ".join(nao_achou))
        sobrando = sorted(set(encontradas) - usadas)
        print("\nSiglas da ANEEL que não foram usadas (normalizadas):")
        print("  " + ", ".join(sobrando))

    if args.simular:
        print("\nSimulação: nada foi gravado.")
        return
    dados["atualizado_em"] = hoje.isoformat()
    salvar(dados)
    print(f"\n{ARQUIVO} atualizado.")


if __name__ == "__main__":
    main()
