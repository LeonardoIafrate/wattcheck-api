"""API de gestão de energia residencial."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import admins, calculadora, clientes, eletrodomesticos


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Energia Residencial API",
    description=(
        "Cadastre os eletrodomésticos de uma casa e descubra quanto cada um custa por dia ou por mês "
        "e quais pesam mais na conta de luz."
    ),
    version="2.0.0",
    openapi_tags=[
        {"name": "Clientes", "description": "Moradores cadastrados"},
        {"name": "Eletrodomésticos", "description": "Aparelhos de cada cliente, com potência e horas de uso"},
        {"name": "Consumo", "description": "Cálculos de kWh e custo em reais"},
        {"name": "Administradores", "description": "Usuários administradores (senha guardada com bcrypt)"},
    ],
    lifespan=lifespan,
)

app.include_router(clientes.router)
app.include_router(eletrodomesticos.router)
app.include_router(calculadora.router)
app.include_router(admins.router)


@app.get("/", include_in_schema=False)
def raiz():
    return {"mensagem": "Energia Residencial API. Documentação em /docs"}
