"""Envio de e-mail por API HTTP, sem dependência extra: Brevo (https://brevo.com) ou Resend.

A Render bloqueia SMTP no plano grátis, por isso o envio é pela API HTTP de um desses serviços.
Com BREVO_API_KEY, usa a Brevo; senão, com RESEND_API_KEY, usa a Resend. Sem nenhuma das duas,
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
URL_RESEND = "https://api.resend.com/emails"


def configurado() -> bool:
    return bool(config.BREVO_API_KEY or config.RESEND_API_KEY)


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


def _pedido_resend(para: str, assunto: str, texto: str, html: str) -> urllib.request.Request:
    corpo = {"from": config.EMAIL_REMETENTE, "to": [para], "subject": assunto, "text": texto, "html": html}
    return urllib.request.Request(
        URL_RESEND,
        data=json.dumps(corpo).encode(),
        method="POST",
        headers={
            "Authorization": f"Bearer {config.RESEND_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "wattcheck-api",
        },
    )


def enviar(para: str, assunto: str, texto: str, html: str) -> bool:
    """Envia o e-mail e diz se deu certo. Uma falha só vai para o log, sem derrubar a requisição."""
    montar = _pedido_brevo if config.BREVO_API_KEY else _pedido_resend
    try:
        with urllib.request.urlopen(montar(para, assunto, texto, html), timeout=10) as resposta:
            return 200 <= resposta.status < 300
    except urllib.error.HTTPError as erro:
        log.warning("O serviço de e-mail recusou o envio para %s: %s %s", para, erro.code, erro.read()[:300])
    except (urllib.error.URLError, TimeoutError) as erro:
        log.warning("Não foi possível falar com o serviço de e-mail: %s", erro)
    return False
