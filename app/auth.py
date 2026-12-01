"""Dependências de autenticação: quem está logado e o que pode acessar."""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.seguranca import ler_token

oauth2 = OAuth2PasswordBearer(tokenUrl="auth/login")  # relativo: funciona também atrás do /api


def usuario_atual(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> models.Usuario:
    usuario_id = ler_token(token)
    usuario = db.get(models.Usuario, usuario_id) if usuario_id is not None else None
    if usuario is None or not usuario.ativo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Faça login novamente",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return usuario


def admin_atual(usuario: models.Usuario = Depends(usuario_atual)) -> models.Usuario:
    if not usuario.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Apenas administradores")
    return usuario


def residencia_do_membro(db: Session, residencia_id: int, usuario: models.Usuario) -> models.Residencia:
    """Devolve a residência se o usuário for membro dela. Para quem não é membro,
    responde 404, sem revelar se a residência existe."""
    vinculo = db.get(models.Membro, (residencia_id, usuario.id))
    if vinculo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Residência não encontrada")
    return vinculo.residencia


def residencia_do_dono(db: Session, residencia_id: int, usuario: models.Usuario) -> models.Residencia:
    residencia = residencia_do_membro(db, residencia_id, usuario)
    if residencia.dono_id != usuario.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Apenas o dono da residência pode fazer isso"
        )
    return residencia
