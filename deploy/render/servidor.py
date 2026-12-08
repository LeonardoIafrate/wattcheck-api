"""Servidor da demonstração na Render: a API em /api e o front (build do Vite) no resto do site.

Faz o papel do nginx do docker-compose num processo só, porque o plano grátis da Render
roda um container por serviço. Uso: uvicorn servidor:app (com este arquivo na pasta do projeto).
"""

import os

from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

from app.main import app as api

PASTA_DO_SITE = os.getenv("PASTA_DO_SITE", "/site")


class SiteReact(StaticFiles):
    """Arquivos do build. Rotas do React Router (/casas/1, /entrar...) caem no index.html."""

    async def get_response(self, path, scope):
        try:
            resposta = await super().get_response(path, scope)
        except HTTPException as erro:
            if erro.status_code != 404:
                raise
            return await super().get_response("index.html", scope)
        if path.startswith("assets/"):
            # Arquivos do build têm hash no nome: podem ficar em cache por muito tempo
            resposta.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return resposta


app = Starlette(
    routes=[Mount("/api", app=api), Mount("/", app=SiteReact(directory=PASTA_DO_SITE, html=True))],
    # Montada aqui dentro, a API não roda o próprio lifespan (que atualiza o banco): este roda por ela
    lifespan=lambda _: api.router.lifespan_context(api),
)
