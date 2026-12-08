import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config, envio_email, models, schemas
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
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Use o e-mail no campo `username`. Devolve o token para enviar no cabeçalho
    `Authorization: Bearer <token>` (no Swagger, use o botão Authorize).

    Depois de 5 senhas erradas seguidas, o login daquele e-mail trava por 15 minutos: até lá,
    até a senha certa recebe o mesmo 401 de senha errada. Vale também para e-mails sem conta.

    Um IP com 20 senhas erradas em 15 minutos, somando todos os e-mails, fica 15 minutos sem
    poder tentar (429). Esse limite é do IP e não diz nada sobre a conta."""
    agora = datetime.now()
    ip = request.client.host if request.client else "desconhecido"
    por_ip = _confere_ip(db, ip, agora)

    email = form.username.strip().lower()
    usuario = db.scalar(select(models.Usuario).where(models.Usuario.email == email))
    # A senha é sempre conferida, antes de tudo: sem conta, contra um hash falso. Assim toda
    # resposta leva o mesmo tempo, com ou sem conta, travada ou não.
    senha_certa = verificar_senha(form.password, usuario.senha_hash if usuario else hash_falso())

    tentativa = db.get(models.TentativaLogin, email)
    if tentativa and tentativa.travado_ate:
        if tentativa.travado_ate > agora:
            _conta_falha_do_ip(por_ip, agora)  # tentar um e-mail travado também conta para o IP
            db.commit()
            _recusa_travado()
        tentativa.falhas, tentativa.travado_ate = 0, None  # a trava venceu: começa a contar de novo

    if usuario is None or not senha_certa:
        _conta_falha_do_ip(por_ip, agora)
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
        db.delete(tentativa)  # login certo zera a contagem do e-mail
    db.commit()
    if not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Esta conta está bloqueada")
    return schemas.Token(access_token=criar_token(usuario.id))


SENHA_ERRADA = "E-mail ou senha incorretos"


def _confere_ip(db: Session, ip: str, agora: datetime) -> models.TentativaIp:
    """Recusa na hora o IP travado, antes de conferir a senha. Devolve o contador do IP,
    com a janela de 15 minutos já renovada se a anterior acabou."""
    por_ip = db.get(models.TentativaIp, ip)
    if por_ip is None:
        por_ip = models.TentativaIp(ip=ip, falhas=0, janela_inicio=agora)
        db.add(por_ip)
    if por_ip.travado_ate and por_ip.travado_ate > agora:
        segundos = int((por_ip.travado_ate - agora).total_seconds()) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login deste endereço. Tente de novo mais tarde.",
            headers={"Retry-After": str(segundos)},
        )
    if por_ip.janela_inicio <= agora - timedelta(minutes=config.LOGIN_IP_JANELA_MINUTOS):
        por_ip.falhas, por_ip.janela_inicio, por_ip.travado_ate = 0, agora, None
    return por_ip


def _conta_falha_do_ip(por_ip: models.TentativaIp, agora: datetime) -> None:
    """Um login certo não zera o IP: senão bastaria entrar na própria conta para continuar."""
    por_ip.falhas += 1
    if por_ip.falhas >= config.LOGIN_IP_MAX_FALHAS:
        por_ip.travado_ate = agora + timedelta(minutes=config.LOGIN_IP_TRAVA_MINUTOS)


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
def esqueci_senha(dados: schemas.EsqueciSenha, tarefas: BackgroundTasks, db: Session = Depends(get_db)):
    """A resposta é sempre a mesma, com ou sem conta, para não revelar quem tem conta.

    Quando a conta existe e está ativa, gera um link que vale 30 minutos e uma vez só, e os
    links pedidos antes deixam de valer. O link vai por e-mail (Brevo ou Resend) depois da resposta, para
    o tempo de resposta não mostrar se a conta existe. Sem chave de e-mail, aparece no log da API."""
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
        tarefas.add_task(enviar_link, usuario.email, f"{config.FRONT_URL}/redefinir-senha?codigo={codigo}")
    return schemas.Mensagem(mensagem=PEDIDO_RECEBIDO)


def enviar_link(email: str, link: str) -> None:
    """Manda o link por e-mail. Sem serviço de e-mail configurado, escreve o link no log."""
    if not envio_email.configurado():
        log.info("Link para redefinir a senha de %s: %s", email, link)
        return
    minutos = config.REDEFINICAO_MINUTOS
    texto = (
        "Recebemos um pedido para redefinir a senha da sua conta no WattCheck.\n\n"
        f"Para criar uma senha nova, abra este link (vale {minutos} minutos e uma vez só):\n{link}\n\n"
        "Se não foi você, ignore este e-mail: a sua senha continua a mesma."
    )
    html = (
        "<p>Recebemos um pedido para redefinir a senha da sua conta no WattCheck.</p>"
        f'<p><a href="{link}">Criar uma senha nova</a></p>'
        f"<p>O link vale {minutos} minutos e uma vez só. Se não foi você, ignore este e-mail: "
        "a sua senha continua a mesma.</p>"
    )
    if envio_email.enviar(email, "Redefinir a sua senha do WattCheck", texto, html):
        log.info("Link para redefinir a senha enviado para %s", email)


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
