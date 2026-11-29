"""Configurações lidas de variáveis de ambiente (ou do arquivo .env)."""

import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./energia.db")

# Tarifa padrão em R$ por kWh: tarifa residencial B1 da Enel SP em 2026, sem impostos
# (ICMS, PIS/COFINS) e sem bandeira tarifária. Pode ser trocada no .env ou por requisição.
TARIFA_KWH = float(os.getenv("TARIFA_KWH", "0.79"))

# Chave usada para assinar os tokens de login (JWT). Em produção, defina uma chave
# longa e secreta no .env. O valor padrão só serve para rodar o projeto localmente.
SECRET_KEY = os.getenv("SECRET_KEY", "troque-esta-chave-no-arquivo-env")
TOKEN_EXPIRA_MINUTOS = int(os.getenv("TOKEN_EXPIRA_MINUTOS", "60"))

# Custo do bcrypt. 12 é um bom padrão. Os testes usam 4 para rodar mais rápido.
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))
