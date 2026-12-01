"""API de gestão de energia residencial."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGENS
from app.database import Base, engine
from app.routers import (
    administracao,
    aparelhos_da_casa,
    autenticacao,
    calculadora,
    contas_de_luz,
    convites,
    eletrodomesticos,
    familia,
    residencias,
    tarifas,
    usuarios,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Energia Residencial API",
    description=(
        "Cadastre os eletrodomésticos da sua casa e descubra quanto cada um custa por dia ou por mês "
        "e quais pesam mais na conta de luz. Convide quem mora com você para a sua família e "
        "compartilhem a mesma casa.\n\n"
        "Para testar: crie uma conta em `/auth/registro`, clique em **Authorize** e entre com o "
        "e-mail e a senha."
    ),
    version="3.0.0",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "Login", "description": "Criar conta e entrar"},
        {"name": "Minha conta", "description": "Os seus dados. Ninguém mais tem acesso a eles"},
        {"name": "Residências e família", "description": "Casas, membros e convites"},
        {"name": "Convites", "description": "Convites que você recebeu"},
        {"name": "Eletrodomésticos", "description": "Aparelhos da casa, com potência e horas de uso"},
        {"name": "Consumo", "description": "Cálculos de kWh e custo em reais"},
        {"name": "Administração", "description": "Gerenciar contas (só administradores)"},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGENS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(autenticacao.router)
app.include_router(usuarios.router)
app.include_router(residencias.router)
app.include_router(familia.router)
app.include_router(aparelhos_da_casa.router)
app.include_router(contas_de_luz.router)
app.include_router(convites.router)
app.include_router(eletrodomesticos.router)
app.include_router(calculadora.router)
app.include_router(tarifas.router)
app.include_router(administracao.router)


@app.get("/", include_in_schema=False)
def raiz():
    return {"mensagem": "Energia Residencial API. Documentação em /docs"}
