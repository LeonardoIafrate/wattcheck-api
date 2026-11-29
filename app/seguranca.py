"""Senhas (bcrypt) e tokens de login (JWT)."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app import config

ALGORITMO = "HS256"


def hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)).decode("utf-8")


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))


def criar_token(usuario_id: int) -> str:
    expira = datetime.now(UTC) + timedelta(minutes=config.TOKEN_EXPIRA_MINUTOS)
    return jwt.encode({"sub": str(usuario_id), "exp": expira}, config.SECRET_KEY, algorithm=ALGORITMO)


def ler_token(token: str) -> int | None:
    """Devolve o id do usuário, ou None se o token for inválido ou estiver vencido."""
    try:
        dados = jwt.decode(token, config.SECRET_KEY, algorithms=[ALGORITMO])
        return int(dados["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
