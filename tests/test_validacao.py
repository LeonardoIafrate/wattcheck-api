from datetime import date

import pytest

from app import validacao
from app.seguranca import hash_senha, verificar_senha


@pytest.mark.parametrize("cpf", ["111.444.777-35", "11144477735", "529.982.247-25"])
def test_cpf_valido_volta_so_com_digitos(cpf):
    assert validacao.normaliza_cpf(cpf) == cpf.replace(".", "").replace("-", "")


@pytest.mark.parametrize(
    "cpf", ["111.444.777-36", "111.111.111-11", "123", "111.444.77735", "abc.def.ghi-jk"]
)
def test_cpf_invalido(cpf):
    assert validacao.normaliza_cpf(cpf) is None


def test_problemas_senha_lista_o_que_falta():
    assert validacao.problemas_senha("Senha@123") == []
    assert set(validacao.problemas_senha("abc")) == {
        "ter pelo menos 8 caracteres",
        "ter uma letra maiúscula",
        "ter um número",
        "ter um caractere especial",
    }


def test_nomes():
    assert validacao.nome_pessoa_valido("João da Silva")
    assert validacao.nome_pessoa_valido("Ana D'Ávila")
    assert not validacao.nome_pessoa_valido("João 123")
    assert validacao.nome_aparelho_valido("Ar-condicionado 9000 BTU")
    assert not validacao.nome_aparelho_valido("")


def test_email():
    assert validacao.email_valido("joao.silva+teste@email.com.br")
    assert not validacao.email_valido("joao@")
    assert not validacao.email_valido("sem-arroba.com")


def test_idade():
    assert validacao.idade_em(date(2000, 6, 15), date(2018, 6, 14)) == 17
    assert validacao.idade_em(date(2000, 6, 15), date(2018, 6, 15)) == 18


def test_hash_de_senha():
    senha_hash = hash_senha("Senha@123")
    assert senha_hash != "Senha@123"
    assert verificar_senha("Senha@123", senha_hash)
    assert not verificar_senha("outra", senha_hash)
