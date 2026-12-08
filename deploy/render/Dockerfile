# Imagem única para a demonstração na Render: front e API no mesmo serviço e no mesmo endereço
# (a API em /api, como no docker-compose), porque o plano grátis tem um container por serviço.
# O banco é SQLite dentro do container: a cada reinício ele volta aos dados de demonstração.

FROM node:22-slim AS front
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web .
# A API fica no mesmo endereço do site, em /api
ARG VITE_CONTA_DEMO=""
ENV VITE_API_URL=/api VITE_CONTA_DEMO=$VITE_CONTA_DEMO
RUN npm run build

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATABASE_URL=sqlite:////dados/energia.db \
    DADOS_INICIAIS=completo \
    PORT=10000

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini .
COPY app app
COPY migracoes migracoes
COPY scripts scripts
COPY deploy/render/servidor.py .
COPY deploy/render/iniciar.sh /usr/local/bin/iniciar
COPY --from=front /web/dist /site

RUN sed -i 's/\r$//' /usr/local/bin/iniciar && chmod +x /usr/local/bin/iniciar \
    && useradd --create-home wattcheck && mkdir /dados && chown wattcheck /dados
USER wattcheck

EXPOSE 10000
CMD ["iniciar"]
