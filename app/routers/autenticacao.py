import math
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config, models, schemas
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
    `Authorization: Bearer <token>` (no Swagger, use o botão Authorize).

    Depois de 5 senhas erradas seguidas, o login da conta trava por 15 minutos (429),
    mesmo com a senha certa. E-mail que não existe recebe sempre o mesmo 401."""
    usuario = db.scalar(select(models.Usuario).where(models.Usuario.email == form.username.strip().lower()))
    if usuario is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=SENHA_ERRADA)

    agora = datetime.now()
    if usuario.travado_ate and usuario.travado_ate > agora:
        _recusa_travado(usuario.travado_ate - agora)

    if not verificar_senha(form.password, usuario.senha_hash):
        usuario.tentativas_falhas += 1
        if usuario.tentativas_falhas >= config.LOGIN_MAX_TENTATIVAS:
            usuario.tentativas_falhas = 0
            usuario.travado_ate = agora + timedelta(minutes=config.LOGIN_TRAVA_MINUTOS)
            db.commit()
            _recusa_travado(timedelta(minutes=config.LOGIN_TRAVA_MINUTOS))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=SENHA_ERRADA)

    usuario.tentativas_falhas, usuario.travado_ate = 0, None
    db.commit()
    if not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Esta conta está bloqueada")
    return schemas.Token(access_token=criar_token(usuario.id))


SENHA_ERRADA = "E-mail ou senha incorretos"


def _recusa_travado(falta: timedelta) -> None:
    minutos = max(1, math.ceil(falta.total_seconds() / 60))
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=f"Muitas senhas erradas seguidas. Tente de novo em {minutos} min",
        headers={"Retry-After": str(math.ceil(falta.total_seconds()))},
    )
