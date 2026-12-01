"""Validações de dados de entrada."""

import re
from datetime import date

EFICIENCIAS = ("A+++", "A++", "A+", "A", "B", "C", "D", "E", "F", "G")

_FORMATO_CPF = re.compile(r"^\d{3}\.\d{3}\.\d{3}-\d{2}$|^\d{11}$")
_NOME_PESSOA = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")
_NOME_APARELHO = re.compile(r"^[\w][\w .\-/+]*$")
_EMAIL = re.compile(r"^[\w.+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")


def normaliza_cpf(cpf: str) -> str | None:
    """Devolve o CPF só com dígitos se ele for válido (formato e dígitos verificadores)."""
    cpf = cpf.strip()
    if not _FORMATO_CPF.match(cpf):
        return None
    digitos = re.sub(r"\D", "", cpf)
    if digitos == digitos[0] * 11:
        return None
    for tamanho in (9, 10):
        soma = sum(
            int(d) * peso for d, peso in zip(digitos[:tamanho], range(tamanho + 1, 1, -1), strict=True)
        )
        verificador = (soma * 10) % 11 % 10
        if verificador != int(digitos[tamanho]):
            return None
    return digitos


def nome_pessoa_valido(nome: str) -> bool:
    return 2 <= len(nome.strip()) <= 100 and bool(_NOME_PESSOA.match(nome.strip()))


NOME_MAX = 60  # nomes, marcas e modelos de aparelho e nome da casa


def nome_aparelho_valido(nome: str) -> bool:
    return 1 <= len(nome.strip()) <= NOME_MAX and bool(_NOME_APARELHO.match(nome.strip()))


def email_valido(email: str) -> bool:
    return len(email) <= 120 and bool(_EMAIL.match(email.strip()))


def problemas_senha(senha: str) -> list[str]:
    """Lista o que falta na senha. Lista vazia significa senha aceita."""
    problemas = []
    if len(senha) < 8:
        problemas.append("ter pelo menos 8 caracteres")
    if not re.search(r"[A-Z]", senha):
        problemas.append("ter uma letra maiúscula")
    if not re.search(r"[a-z]", senha):
        problemas.append("ter uma letra minúscula")
    if not re.search(r"\d", senha):
        problemas.append("ter um número")
    if not re.search(r"[^A-Za-z0-9]", senha):
        problemas.append("ter um caractere especial")
    return problemas


def idade_em(nascimento: date, hoje: date) -> int:
    return hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
