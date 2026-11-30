from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.routers.comum import salvar
from app.seguranca import criar_token, hash_senha, verificar_senha

router = APIRouter(prefix="/auth", tags=["Login"])


@router.post(
    "/registro",
    response_model=schemas.UsuarioSaida,
    status_code=status.HTTP_201_CREATED,
    summary="Cria uma conta de cliente",
)
def registrar(dados: schemas.UsuarioCriar, db: Session = Depends(get_db)):
    """Qualquer pessoa pode criar uma conta, mas sempre como cliente.
    Contas de administrador só são criadas por outro administrador."""
    usuario = models.Usuario(
        cpf=dados.cpf,
        email=dados.email,
        nome=dados.nome,
        data_nascimento=dados.data_nascimento,
        senha_hash=hash_senha(dados.senha),
        papel=models.PAPEL_CLIENTE,
    )
    db.add(usuario)
    salvar(db, "Já existe uma conta com este CPF ou e-mail")
    return usuario


@router.post(
    "/login",
    response_model=schemas.Token,
    summary="Entra com e-mail e senha",
    include_in_schema=False,  # o botão Authorize do Swagger já chama esta rota
)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Use o e-mail no campo `username`. Devolve o token para enviar no cabeçalho
    `Authorization: Bearer <token>` (no Swagger, use o botão Authorize)."""
    usuario = db.scalar(select(models.Usuario).where(models.Usuario.email == form.username.strip().lower()))
    if usuario is None or not verificar_senha(form.password, usuario.senha_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou senha incorretos")
    if not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Esta conta está bloqueada")
    return schemas.Token(access_token=criar_token(usuario.id))
