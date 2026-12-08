"""Envio de e-mail pela API da Resend (https://resend.com), sem dependência extra.

Sem RESEND_API_KEY no ambiente, nada é enviado: quem chama decide o que fazer (o link de
redefinir senha, por exemplo, vai para o log, como antes).
"""

import json
import logging
import urllib.error
import urllib.request

from app import config

log = logging.getLogger("uvicorn.error")

URL_RESEND = "https://api.resend.com/emails"


def configurado() -> bool:
    return bool(config.RESEND_API_KEY)


def enviar(para: str, assunto: str, texto: str, html: str) -> bool:
    """Envia o e-mail e diz se deu certo. Uma falha só vai para o log, sem derrubar a requisição."""
    corpo = json.dumps(
        {"from": config.EMAIL_REMETENTE, "to": [para], "subject": assunto, "text": texto, "html": html}
    ).encode()
    pedido = urllib.request.Request(
        URL_RESEND,
        data=corpo,
        method="POST",
        headers={
            "Authorization": f"Bearer {config.RESEND_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "wattcheck-api",
        },
    )
    try:
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            return 200 <= resposta.status < 300
    except urllib.error.HTTPError as erro:
        log.warning("A Resend recusou o e-mail para %s: %s %s", para, erro.code, erro.read()[:300])
    except (urllib.error.URLError, TimeoutError) as erro:
        log.warning("Não foi possível falar com a Resend: %s", erro)
    return False
