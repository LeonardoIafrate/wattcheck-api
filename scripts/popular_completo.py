"""Cria um banco cheio, com dados realistas, para usar o front de verdade.

Uso:
    python -m scripts.popular_completo               # preenche o banco do .env, se estiver vazio
    python -m scripts.popular_completo --substituir  # guarda o banco atual com outro nome e cria um novo

O que entra (sempre igual a cada execução, porque o sorteio usa uma semente fixa):
- 80 contas de clientes e 2 administradores, com CPF válido; 4 contas bloqueadas
- 30 casas em 12 estados, com a distribuidora principal ou outra do estado
- de 6 a 18 aparelhos por casa, com marca, modelo, selo e potência de aparelhos reais
- famílias de 1 a 5 pessoas, convites aceitos, pendentes, recusados e cancelados
- contas de luz de dezembro de 2025 a novembro de 2026 em 2 de cada 3 casas

A senha de todas as contas é Senha@123. O script mostra no fim algumas contas para entrar.
"""

import argparse
import random
import shutil
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select

from app import calculos, config, models, tarifas
from app.database import SessionLocal, engine
from app.migracoes import atualizar_banco
from app.seguranca import hash_senha

SENHA = "Senha@123"
SEMENTE = 2026
HOJE = date(2026, 12, 1)

NOMES = [
    "Ana",
    "Beatriz",
    "Bruna",
    "Camila",
    "Carla",
    "Clara",
    "Daniela",
    "Eduarda",
    "Fernanda",
    "Gabriela",
    "Helena",
    "Isabela",
    "Juliana",
    "Larissa",
    "Letícia",
    "Luana",
    "Mariana",
    "Natália",
    "Patrícia",
    "Rafaela",
    "Renata",
    "Sofia",
    "Tatiane",
    "Vanessa",
    "Yasmin",
    "Alexandre",
    "André",
    "Bruno",
    "Caio",
    "Carlos",
    "Daniel",
    "Diego",
    "Eduardo",
    "Felipe",
    "Gabriel",
    "Guilherme",
    "Gustavo",
    "Henrique",
    "Igor",
    "João",
    "José",
    "Leonardo",
    "Lucas",
    "Marcelo",
    "Mateus",
    "Paulo",
    "Pedro",
    "Rafael",
    "Ricardo",
    "Rodrigo",
    "Thiago",
    "Vinícius",
]
SOBRENOMES = [
    "Almeida",
    "Alves",
    "Araújo",
    "Barbosa",
    "Barros",
    "Cardoso",
    "Carvalho",
    "Castro",
    "Cavalcanti",
    "Costa",
    "Dias",
    "Duarte",
    "Fernandes",
    "Ferreira",
    "Freitas",
    "Gomes",
    "Lima",
    "Lopes",
    "Martins",
    "Melo",
    "Mendes",
    "Monteiro",
    "Moraes",
    "Moreira",
    "Nascimento",
    "Nogueira",
    "Oliveira",
    "Pereira",
    "Pinto",
    "Ramos",
    "Ribeiro",
    "Rocha",
    "Rodrigues",
    "Santos",
    "Silva",
    "Soares",
    "Souza",
    "Teixeira",
    "Vieira",
]

# Estado: cidades com bairros, e se é quente (mais ar-condicionado e ventilador)
LUGARES = {
    "SP": (
        {
            "São Paulo": ["Vila Mariana", "Pinheiros", "Tatuapé", "Santana"],
            "Campinas": ["Cambuí", "Taquaral"],
            "Santo André": ["Vila Assunção", "Jardim"],
        },
        False,
    ),
    "RJ": (
        {"Rio de Janeiro": ["Tijuca", "Botafogo", "Méier", "Barra da Tijuca"], "Niterói": ["Icaraí"]},
        True,
    ),
    "MG": (
        {"Belo Horizonte": ["Savassi", "Pampulha", "Funcionários"], "Uberlândia": ["Santa Mônica"]},
        False,
    ),
    "PR": ({"Curitiba": ["Batel", "Água Verde", "Portão"], "Londrina": ["Gleba Palhano"]}, False),
    "RS": ({"Porto Alegre": ["Moinhos de Vento", "Menino Deus", "Petrópolis"]}, False),
    "SC": ({"Florianópolis": ["Trindade", "Centro"], "Joinville": ["América"]}, False),
    "BA": ({"Salvador": ["Pituba", "Barra", "Itapuã"]}, True),
    "PE": ({"Recife": ["Boa Viagem", "Casa Forte", "Graças"]}, True),
    "CE": ({"Fortaleza": ["Aldeota", "Meireles", "Messejana"]}, True),
    "GO": ({"Goiânia": ["Setor Bueno", "Setor Marista"]}, True),
    "DF": ({"Brasília": ["Asa Sul", "Asa Norte", "Águas Claras"]}, False),
    "PA": ({"Belém": ["Nazaré", "Umarizal"]}, True),
}
RUAS = [
    "Rua das Acácias",
    "Rua dos Ipês",
    "Avenida Brasil",
    "Rua Sete de Setembro",
    "Rua XV de Novembro",
    "Rua Tiradentes",
    "Avenida Paulista",
    "Rua das Palmeiras",
    "Rua Santos Dumont",
    "Rua Rui Barbosa",
    "Rua Dom Pedro II",
    "Avenida Getúlio Vargas",
    "Rua Marechal Deodoro",
    "Rua José de Alencar",
    "Rua Monteiro Lobato",
    "Rua Cecília Meireles",
    "Rua Machado de Assis",
    "Alameda dos Anjos",
]
NOMES_DE_CASA = ["Casa", "Apartamento", "Casa da praia", "Casa da família", "Apê", "Sítio", "Casa dos pais"]

# Nome, marca, modelo, selo, potência (W), horas por dia (mínimo, máximo), só em lugar quente
CATALOGO = [
    ("Geladeira", "Brastemp", "BRM44HK", "A", 75, (24, 24), False),
    ("Geladeira", "Electrolux", "DB44", "A", 85, (24, 24), False),
    ("Geladeira frost free", "Consul", "CRM50AB", "A", 90, (24, 24), False),
    ("Geladeira duplex", "Samsung", "RT38", "A+", 70, (24, 24), False),
    ("Freezer horizontal", "Metalfrio", "DA302", "B", 120, (24, 24), False),
    ("Chuveiro elétrico", "Lorenzetti", "Acqua Ultra", "E", 6800, (0.4, 1.2), False),
    ("Chuveiro elétrico", "Hydra", "Optima 8T", "E", 7500, (0.3, 1), False),
    ("Chuveiro elétrico", "Fame", "Evolution 5500", "D", 5500, (0.3, 1), False),
    ("Ar-condicionado 9000 BTU", "LG", "S4-Q09WA51A", "A", 820, (3, 9), True),
    ("Ar-condicionado 12000 BTU", "Samsung", "WindFree AR12", "A", 1050, (3, 8), True),
    ("Ar-condicionado 18000 BTU", "Midea", "Xtreme Save 18", "A", 1600, (2, 6), True),
    ("Ventilador de teto", "Arno", "Ultimate VX10", "A", 130, (4, 10), True),
    ("Ventilador de coluna", "Mondial", "VTX-40", "A", 140, (3, 8), False),
    ("Televisão 50 polegadas", "Samsung", "UN50CU7700", "A", 110, (2, 7), False),
    ("Televisão 43 polegadas", "LG", "43UR7800", "A", 85, (2, 6), False),
    ("Televisão 65 polegadas", "TCL", "65C755", "A", 170, (2, 5), False),
    ("Máquina de lavar", "Electrolux", "LES11", "A", 500, (0.5, 1.5), False),
    ("Lava e seca", "LG", "VC4 11kg", "A", 2000, (0.3, 1), False),
    ("Secadora de roupas", "Brastemp", "BSI11", "C", 2300, (0.2, 0.8), False),
    ("Micro-ondas", "Panasonic", "NN-ST27LW", "B", 1200, (0.1, 0.4), False),
    ("Micro-ondas", "Electrolux", "ME3BP", "A", 1100, (0.1, 0.4), False),
    ("Forno elétrico", "Fischer", "Gourmet 44L", "B", 1750, (0.2, 0.7), False),
    ("Air fryer", "Mondial", "AFN-40", "A", 1500, (0.2, 0.6), False),
    ("Air fryer", "Philips Walita", "RI9252", "A", 1400, (0.2, 0.5), False),
    ("Cafeteira", "Nespresso", "Essenza Mini", "A", 1260, (0.05, 0.2), False),
    ("Cafeteira elétrica", "Britânia", "CP15", "A", 550, (0.2, 0.5), False),
    ("Liquidificador", "Oster", "Vortex", "A", 1000, (0.05, 0.15), False),
    ("Lava-louças", "Brastemp", "BLF08", "A", 1500, (0.5, 1), False),
    ("Ferro de passar", "Philips Walita", "GC1905", "B", 1200, (0.1, 0.5), False),
    ("Aspirador de pó", "Electrolux", "Easybox", "B", 1300, (0.1, 0.3), False),
    ("Secador de cabelo", "Taiff", "Black Ion", "B", 1900, (0.1, 0.3), False),
    ("Notebook", "Dell", "Inspiron 15", "A", 65, (3, 9), False),
    ("Computador gamer", "Acer", "Nitro N50", "A", 450, (2, 6), False),
    ("Monitor", "LG", "24MP400", "A", 20, (3, 9), False),
    ("Roteador wi-fi", "TP-Link", "Archer C6", "A", 12, (24, 24), False),
    ("Videogame", "Sony", "PlayStation 5", "A", 200, (1, 4), False),
    ("Bomba da piscina", "Dancor", "CP-4R", "C", 750, (4, 8), True),
    ("Aquecedor elétrico", "Britânia", "AB1100", "C", 1500, (1, 3), False),
    ("Purificador de água", "Electrolux", "PE11B", "A", 90, (2, 6), False),
    ("Lâmpadas LED da casa", "Philips", "LED 9W x 10", "A", 90, (5, 7), False),
    ("Bebedouro", "Libell", "Press Color", "A", 100, (6, 12), False),
]

# Bandeira de cada mês (dez/2025 a nov/2026) e o quanto ela soma por kWh
BANDEIRA_DO_MES = {
    "2025-12": "amarela",
    "2026-01": "verde",
    "2026-02": "verde",
    "2026-03": "verde",
    "2026-04": "verde",
    "2026-05": "amarela",
    "2026-06": "vermelha1",
    "2026-07": "vermelha1",
    "2026-08": "vermelha2",
    "2026-09": "vermelha2",
    "2026-10": "vermelha1",
    "2026-11": "amarela",
}
IMPOSTOS = 1.32  # ICMS, PIS/Cofins e iluminação pública, em média


def cpf_valido(aleatorio: random.Random) -> str:
    while True:
        digitos = [aleatorio.randint(0, 9) for _ in range(9)]
        if len(set(digitos)) > 1:
            break
    for tamanho in (9, 10):
        soma = sum(d * peso for d, peso in zip(digitos, range(tamanho + 1, 1, -1), strict=True))
        digitos.append(soma * 10 % 11 % 10)
    return "".join(map(str, digitos))


def sem_acento(texto: str) -> str:
    trocas = str.maketrans("áâãàéêíóôõúüçÁÉÍÓÚ", "aaaaeeiooouucAEIOU")
    return texto.translate(trocas).lower()


def criar_pessoas(db, aleatorio: random.Random, senha_hash: str) -> list[models.Usuario]:
    pessoas, emails = [], set()
    while len(pessoas) < 80:
        nome = f"{aleatorio.choice(NOMES)} {aleatorio.choice(SOBRENOMES)}"
        if aleatorio.random() < 0.35:
            nome = f"{nome.split()[0]} {aleatorio.choice(SOBRENOMES)} {nome.split()[1]}"
        partes = sem_acento(nome).split()
        email = f"{partes[0]}.{partes[-1]}@email.com"
        if email in emails:
            email = f"{partes[0]}.{partes[-1]}{aleatorio.randint(2, 99)}@email.com"
        if email in emails:
            continue
        emails.add(email)
        nascimento = date(aleatorio.randint(1955, 2005), aleatorio.randint(1, 12), aleatorio.randint(1, 28))
        pessoas.append(
            models.Usuario(
                cpf=cpf_valido(aleatorio),
                email=email,
                nome=nome,
                data_nascimento=nascimento,
                senha_hash=senha_hash,
                papel=models.PAPEL_CLIENTE,
            )
        )
    for pessoa in aleatorio.sample(pessoas, 4):
        pessoa.ativo = False
    admins = [
        models.Usuario(
            cpf=cpf_valido(aleatorio),
            email=email,
            nome=nome,
            data_nascimento=nasc,
            senha_hash=senha_hash,
            papel=models.PAPEL_ADMIN,
        )
        for email, nome, nasc in [
            ("admin@energia.com", "Ana Admin", date(1985, 3, 10)),
            ("suporte@energia.com", "Sérgio Suporte", date(1990, 7, 22)),
        ]
    ]
    db.add_all(pessoas + admins)
    db.flush()
    return pessoas


def criar_aparelhos(aleatorio: random.Random, quente: bool, tamanho: int) -> list[models.Eletrodomestico]:
    """Uma geladeira, um chuveiro (fora do Norte e Nordeste) e o resto sorteado."""
    pode = [a for a in CATALOGO if quente or not a[6]]
    geladeiras = [a for a in pode if a[0].startswith("Geladeira")]
    chuveiros = [a for a in pode if a[0] == "Chuveiro elétrico"]
    escolhidos = [aleatorio.choice(geladeiras)]
    if not quente or aleatorio.random() < 0.4:
        escolhidos.append(aleatorio.choice(chuveiros))
    resto = [a for a in pode if a[0] not in ("Chuveiro elétrico",) and not a[0].startswith("Geladeira")]
    quantos = min(len(resto), aleatorio.randint(4, 8) + tamanho * 2)
    escolhidos += aleatorio.sample(resto, quantos)
    if quente:  # casa quente quase sempre tem ar ou ventilador
        ar = [a for a in resto if "Ar-condicionado" in a[0]]
        if not any("Ar-condicionado" in a[0] or "Ventilador" in a[0] for a in escolhidos):
            escolhidos.append(aleatorio.choice(ar))

    aparelhos, modelos = [], set()
    for nome, marca, modelo, selo, potencia, (hmin, hmax), _ in escolhidos:
        if modelo in modelos:
            continue
        modelos.add(modelo)
        horas = round(aleatorio.uniform(hmin, hmax) * 4) / 4 if hmin != hmax else hmin
        aparelhos.append(
            models.Eletrodomestico(
                nome=nome,
                marca=marca,
                modelo=modelo,
                eficiencia=selo,
                potencia_w=potencia,
                horas_uso_dia=None if aleatorio.random() < 0.06 else max(horas, 0.25),
            )
        )
    return aparelhos


def kwh_por_dia(aparelhos: list[models.Eletrodomestico]) -> tuple[float, float]:
    """kWh por dia da casa: total e só do que esfria (ar e ventilador), que muda com a estação."""
    total = frio = 0.0
    for a in aparelhos:
        if a.horas_uso_dia is None:
            continue
        kwh = calculos.consumo_kwh(a.potencia_w, a.horas_uso_dia)
        total += kwh
        if "Ar-condicionado" in a.nome or "Ventilador" in a.nome:
            frio += kwh
    return total, frio


def contas_do_ano(aleatorio: random.Random, casa: models.Residencia, uf: str) -> list[models.ContaLuz]:
    total, frio = kwh_por_dia(casa.eletrodomesticos)
    esquecidos = aleatorio.uniform(1.04, 1.28)  # aparelhos que ninguém cadastrou
    tarifa = tarifas.da_casa(uf, casa.distribuidora_id).valor
    contas = []
    for mes, bandeira in BANDEIRA_DO_MES.items():
        if aleatorio.random() < 0.08:
            continue  # mês que ninguém registrou
        ano, m = map(int, mes.split("-"))
        dias = (date(ano + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
        verao = 1.45 if m in (12, 1, 2, 3) else 0.6 if m in (6, 7, 8) else 1.0
        kwh = ((total - frio) + frio * verao) * dias * esquecidos * aleatorio.uniform(0.94, 1.06)
        kwh = round(max(kwh, 30))
        valor = round(kwh * (tarifa + config.BANDEIRAS[bandeira]) * IMPOSTOS, 2)
        contas.append(
            models.ContaLuz(mes=mes, kwh=kwh, valor_reais=None if aleatorio.random() < 0.1 else valor)
        )
    return contas


def quando(aleatorio: random.Random, dias_atras_max: int, dias_atras_min: int = 0) -> datetime:
    dias = aleatorio.randint(dias_atras_min, dias_atras_max)
    return datetime.combine(HOJE, datetime.min.time()) - timedelta(
        days=dias, minutes=aleatorio.randint(0, 1439)
    )


def criar_casas(db, aleatorio: random.Random, pessoas: list[models.Usuario]) -> list[models.Residencia]:
    ativas = [p for p in pessoas if p.ativo]
    donos = aleatorio.sample(ativas, 30)
    vagas = {p.id: 2 for p in ativas}  # cada pessoa entra em até 2 casas
    for dono in donos:
        vagas[dono.id] -= 1
    casas = []
    for i, dono in enumerate(donos):
        uf = (
            list(LUGARES)[i % len(LUGARES)]
            if i < 24
            else aleatorio.choice(["SP", "RJ", "MG", "PR", "BA", "PE"])
        )
        cidades, quente = LUGARES[uf]
        cidade = aleatorio.choice(list(cidades))
        bairro = aleatorio.choice(cidades[cidade])
        sobrenome = dono.nome.split()[-1]
        tipo = aleatorio.choice(NOMES_DE_CASA)
        nome = f"{tipo} {sobrenome}" if tipo != "Casa da família" else f"Casa da família {sobrenome}"
        outras = tarifas.do_estado(uf)[1:]
        distribuidora = aleatorio.choice(outras).id if outras and aleatorio.random() < 0.2 else None
        tamanho = aleatorio.choice([0, 1, 1, 2, 2, 3])  # 0 = apartamento pequeno, 3 = casa grande
        casa = models.Residencia(
            nome=nome,
            endereco=f"{aleatorio.choice(RUAS)}, {aleatorio.randint(10, 2500)} - {bairro}, {cidade}",
            uf=uf,
            distribuidora_id=distribuidora,
            dono_id=dono.id,
        )
        entrada = quando(aleatorio, 400, 200)
        casa.membros = [models.Membro(usuario_id=dono.id, entrou_em=entrada)]
        casa.eletrodomesticos = criar_aparelhos(aleatorio, quente, tamanho)

        # Família: quem aceitou o convite vira membro
        candidatos = [p for p in ativas if vagas[p.id] > 0 and p.id != dono.id]
        familia = aleatorio.sample(candidatos, min(len(candidatos), aleatorio.choice([0, 1, 1, 2, 2, 3, 4])))
        casa.convites = []
        for pessoa in familia:
            vagas[pessoa.id] -= 1
            convite_em = quando(aleatorio, 190, 20)
            aceite = convite_em + timedelta(hours=aleatorio.randint(1, 72))
            casa.convites.append(
                models.Convite(
                    convidado_id=pessoa.id,
                    status=models.CONVITE_ACEITO,
                    criado_em=convite_em,
                    respondido_em=aceite,
                )
            )
            casa.membros.append(models.Membro(usuario_id=pessoa.id, entrou_em=aceite))
        casas.append(casa)
    db.add_all(casas)
    db.flush()

    for casa in casas:
        if aleatorio.random() < 0.67:
            casa.contas_luz = contas_do_ano(aleatorio, casa, casa.uf)

    # Convites ainda sem resposta, recusados e cancelados
    for status, quantos in [
        (models.CONVITE_PENDENTE, 12),
        (models.CONVITE_RECUSADO, 6),
        (models.CONVITE_CANCELADO, 4),
    ]:
        for _ in range(quantos):
            casa = aleatorio.choice(casas)
            membros = {m.usuario_id for m in casa.membros} | {c.convidado_id for c in casa.convites}
            fora = [p for p in ativas if p.id not in membros]
            pessoa = aleatorio.choice(fora)
            criado = quando(aleatorio, 30 if status == models.CONVITE_PENDENTE else 120, 1)
            respondido = (
                None
                if status == models.CONVITE_PENDENTE
                else criado + timedelta(hours=aleatorio.randint(2, 96))
            )
            casa.convites.append(
                models.Convite(
                    convidado_id=pessoa.id, status=status, criado_em=criado, respondido_em=respondido
                )
            )
    return casas


def guardar_banco_atual() -> Path | None:
    """Renomeia o arquivo do banco SQLite atual para energia-antes-AAAAMMDD-HHMM.db."""
    if not config.DATABASE_URL.startswith("sqlite:///"):
        sys.exit("--substituir só funciona com SQLite. Esvazie o banco antes de rodar o script.")
    arquivo = Path(config.DATABASE_URL.removeprefix("sqlite:///"))
    if not arquivo.exists():
        return None
    engine.dispose()
    copia = arquivo.with_name(f"{arquivo.stem}-antes-{datetime.now():%Y%m%d-%H%M}{arquivo.suffix}")
    shutil.move(arquivo, copia)
    return copia


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--substituir", action="store_true", help="guarda o banco atual com outro nome e cria um novo"
    )
    args = parser.parse_args()

    if args.substituir:
        copia = guardar_banco_atual()
        if copia:
            print(f"O banco anterior foi guardado em {copia}.")
    atualizar_banco()

    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(models.Usuario)):
            print("O banco já tem contas. Para não misturar dados, rode com --substituir:")
            print("  python -m scripts.popular_completo --substituir")
            print("O banco atual fica guardado com outro nome, nada é apagado.")
            return

        aleatorio = random.Random(SEMENTE)
        pessoas = criar_pessoas(db, aleatorio, hash_senha(SENHA))
        casas = criar_casas(db, aleatorio, pessoas)
        db.commit()

        aparelhos = sum(len(c.eletrodomesticos) for c in casas)
        contas = sum(len(c.contas_luz) for c in casas)
        convites = sum(len(c.convites) for c in casas)
        print(
            f"Pronto: {len(pessoas) + 2} contas, {len(casas)} casas, {aparelhos} aparelhos, "
            f"{convites} convites e {contas} contas de luz."
        )
        print(f"\nSenha de todas as contas: {SENHA}. Algumas para começar:")
        maior = max(casas, key=lambda c: len(c.membros))
        print(
            f'  {maior.dono.email:<32} dono de "{maior.nome}", a maior família ({len(maior.membros)} pessoas)'
        )
        membro = next(m.usuario for m in maior.membros if m.usuario_id != maior.dono_id)
        print(f'  {membro.email:<32} membro de "{maior.nome}"')
        pendente = next(c for casa in casas for c in casa.convites if c.status == models.CONVITE_PENDENTE)
        print(f'  {pendente.convidado.email:<32} tem convite pendente para "{pendente.residencia.nome}"')
        bloqueada = next(p for p in pessoas if not p.ativo)
        print(f"  {bloqueada.email:<32} conta bloqueada (o login responde 403)")
        print(f"  {'admin@energia.com':<32} administrador")


if __name__ == "__main__":
    main()
