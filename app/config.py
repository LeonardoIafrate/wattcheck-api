"""Configurações lidas de variáveis de ambiente (ou do arquivo .env)."""

import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./energia.db")

# Tarifa padrão em R$ por kWh: tarifa residencial B1 da Enel SP em 2026, sem impostos
# (ICMS, PIS/COFINS) e sem bandeira tarifária. Pode ser trocada no .env ou por requisição.
TARIFA_KWH = float(os.getenv("TARIFA_KWH", "0.79"))
