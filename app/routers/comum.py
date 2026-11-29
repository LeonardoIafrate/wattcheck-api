"""Funções usadas por mais de um router."""

from fastapi import HTTPException, Path, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.validacao import normaliza_cpf


def cpf_da_rota(cpf: str = Path(description="CPF com ou sem pontuação", examples=["111.444.777-35"])) -> str:
    cpf_normalizado = normaliza_cpf(cpf)
    if cpf_normalizado is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="CPF inválido")
    return cpf_normalizado


def salvar(db: Session, mensagem_conflito: str) -> None:
    """Confirma a transação. Violação de chave única vira 409 em vez de erro 500."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mensagem_conflito) from None


def aplicar_alteracoes(objeto, dados: dict, campos_opcionais: frozenset[str] = frozenset()) -> None:
    """Copia só os campos enviados no PATCH. Campos obrigatórios não aceitam null."""
    for campo, valor in dados.items():
        if valor is None and campo not in campos_opcionais:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"O campo '{campo}' não pode ser nulo",
            )
        setattr(objeto, campo, valor)
