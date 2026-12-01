import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config, models, schemas
from app.database import get_db
from app.routers.comum import salvar
from app.seguranca import criar_token, hash_codigo, hash_falso, hash_senha, novo_codigo, verificar_senha

router = APIRouter(prefix="/auth", tags=["Login"])

# O logger do uvicorn já aparece no terminal sem configurar nada
log = logging.getLogger("uvicorn.error")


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

    Depois de 5 senhas erradas seguidas, o login daquele e-mail trava por 15 minutos: até lá,
    até a senha certa recebe o mesmo 401 de senha errada. Vale também para e-mails sem conta."""
    email = form.username.strip().lower()
    usuario = db.scalar(select(models.Usuario).where(models.Usuario.email == email))
    # A senha é sempre conferida, antes de tudo: sem conta, contra um hash falso. Assim toda
    # resposta leva o mesmo tempo, com ou sem conta, travada ou não.
    senha_certa = verificar_senha(form.password, usuario.senha_hash if usuario else hash_falso())

    agora = datetime.now()
    tentativa = db.get(models.TentativaLogin, email)
    if tentativa and tentativa.travado_ate:
        if tentativa.travado_ate > agora:
            _recusa_travado()
        tentativa.falhas, tentativa.travado_ate = 0, None  # a trava venceu: começa a contar de novo

    if usuario is None or not senha_certa:
        if tentativa is None:
            tentativa = models.TentativaLogin(email=email, falhas=0)
            db.add(tentativa)
        tentativa.falhas += 1
        if tentativa.falhas >= config.LOGIN_MAX_TENTATIVAS:
            tentativa.falhas = 0
            tentativa.travado_ate = agora + timedelta(minutes=config.LOGIN_TRAVA_MINUTOS)
            db.commit()
            _recusa_travado()
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=SENHA_ERRADA)

    if tentativa:
        db.delete(tentativa)  # login certo zera a contagem
        db.commit()
    if not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Esta conta está bloqueada")
    return schemas.Token(access_token=criar_token(usuario.id))


SENHA_ERRADA = "E-mail ou senha incorretos"


def _recusa_travado() -> None:
    """Travado responde igual a senha errada: quem tenta adivinhar não descobre que a conta
    existe nem que travou. Quem é dono da conta espera os 15 minutos ou pede ao admin."""
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=SENHA_ERRADA)


PEDIDO_RECEBIDO = "Se existir uma conta com esse e-mail, enviamos um link para redefinir a senha."
LINK_INVALIDO = "Este link é inválido, já foi usado ou venceu. Peça outro em Esqueci minha senha."


@router.post(
    "/esqueci-senha",
    response_model=schemas.Mensagem,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Pede um link para redefinir a senha",
)
def esqueci_senha(dados: schemas.EsqueciSenha, db: Session = Depends(get_db)):
    """A resposta é sempre a mesma, com ou sem conta, para não revelar quem tem conta.

    Quando a conta existe e está ativa, gera um link que vale 30 minutos e uma vez só, e os
    links pedidos antes deixam de valer. Ainda não há envio de e-mail: o link aparece no
    terminal da API."""
    email = dados.email.strip().lower()
    usuario = db.scalar(select(models.Usuario).where(models.Usuario.email == email))
    if usuario and usuario.ativo:
        agora = datetime.now()
        for antigo in db.scalars(
            select(models.RedefinicaoSenha).where(
                models.RedefinicaoSenha.usuario_id == usuario.id, models.RedefinicaoSenha.usado_em.is_(None)
            )
        ):
            antigo.usado_em = agora
        codigo = novo_codigo()
        db.add(
            models.RedefinicaoSenha(
                usuario_id=usuario.id,
                codigo_hash=hash_codigo(codigo),
                expira_em=agora + timedelta(minutes=config.REDEFINICAO_MINUTOS),
            )
        )
        db.commit()
        enviar_link(usuario.email, f"{config.FRONT_URL}/redefinir-senha?codigo={codigo}")
    return schemas.Mensagem(mensagem=PEDIDO_RECEBIDO)


def enviar_link(email: str, link: str) -> None:
    """Por enquanto só escreve no terminal. Quando houver um serviço de e-mail, é aqui."""
    log.info("Link para redefinir a senha de %s: %s", email, link)


@router.post(
    "/redefinir-senha",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Troca a senha com o código do link",
)
def redefinir_senha(dados: schemas.RedefinirSenha, db: Session = Depends(get_db)):
    """Depois de trocar, o link não vale mais e a trava de senhas erradas daquele e-mail
    é zerada. Os tokens de login que já existiam continuam valendo até vencer."""
    agora = datetime.now()
    Redefinicao = models.RedefinicaoSenha
    pedido = db.scalar(select(Redefinicao).where(Redefinicao.codigo_hash == hash_codigo(dados.codigo)))
    if pedido is None or pedido.usado_em is not None or pedido.expira_em <= agora:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=LINK_INVALIDO)
    pedido.usado_em = agora
    pedido.usuario.senha_hash = hash_senha(dados.nova_senha)
    tentativa = db.get(models.TentativaLogin, pedido.usuario.email)
    if tentativa:
        db.delete(tentativa)
    db.commit()
