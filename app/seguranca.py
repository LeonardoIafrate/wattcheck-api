"""Senhas (bcrypt) e tokens de login (JWT)."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from functools import cache

import bcrypt
import jwt

from app import config

ALGORITMO = "HS256"


def hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)).decode("utf-8")


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))


@cache
def hash_falso() -> str:
    """Hash usado quando o e-mail não tem conta. Conferir a senha contra ele leva o mesmo
    tempo que contra um hash de verdade, então o tempo de resposta não revela quem tem conta."""
    return hash_senha(secrets.token_urlsafe(16))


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


def novo_codigo() -> str:
    """Código do link de redefinição de senha: longo demais para ser adivinhado."""
    return secrets.token_urlsafe(32)


def hash_codigo(codigo: str) -> str:
    """O banco guarda só o SHA-256 do código. O código é aleatório e longo, então não
    precisa do bcrypt (que é lento de propósito para senhas, que são curtas)."""
    return hashlib.sha256(codigo.encode("utf-8")).hexdigest()
