"""Envio de e-mail pela API HTTP da Brevo (https://brevo.com), sem dependência extra.

A Render bloqueia SMTP no plano grátis, por isso o envio é pela API HTTP. Sem BREVO_API_KEY,
nada é enviado: quem chama decide o que fazer (o link de redefinir senha vai para o log).
"""

import json
import logging
import urllib.error
import urllib.request
from email.utils import parseaddr

from app import config

log = logging.getLogger("uvicorn.error")

URL_BREVO = "https://api.brevo.com/v3/smtp/email"


def configurado() -> bool:
    return bool(config.BREVO_API_KEY)


def _pedido_brevo(para: str, assunto: str, texto: str, html: str) -> urllib.request.Request:
    nome, endereco = parseaddr(config.EMAIL_REMETENTE)
    corpo = {
        "sender": {"name": nome or "WattCheck", "email": endereco},
        "to": [{"email": para}],
        "subject": assunto,
        "textContent": texto,
        "htmlContent": html,
    }
    return urllib.request.Request(
        URL_BREVO,
        data=json.dumps(corpo).encode(),
        method="POST",
        headers={
            "api-key": config.BREVO_API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )


def enviar(para: str, assunto: str, texto: str, html: str) -> bool:
    """Envia o e-mail e diz se deu certo. Uma falha só vai para o log, sem derrubar a requisição."""
    try:
        with urllib.request.urlopen(_pedido_brevo(para, assunto, texto, html), timeout=10) as resposta:
            return 200 <= resposta.status < 300
    except urllib.error.HTTPError as erro:
        log.warning("O serviço de e-mail recusou o envio para %s: %s %s", para, erro.code, erro.read()[:300])
    except (urllib.error.URLError, TimeoutError) as erro:
        log.warning("Não foi possível falar com o serviço de e-mail: %s", erro)
    return False
