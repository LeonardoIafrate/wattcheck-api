# Imagem da API. Para subir tudo junto (API + front), use: docker compose up --build
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATABASE_URL=sqlite:////dados/energia.db

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini .
COPY app app
COPY migracoes migracoes
COPY scripts scripts
COPY docker/api-inicio.sh /usr/local/bin/api-inicio

# Tira o \r caso o arquivo tenha vindo do Windows com CRLF, e roda sem ser root
RUN sed -i 's/\r$//' /usr/local/bin/api-inicio && chmod +x /usr/local/bin/api-inicio \
    && useradd --create-home wattcheck && mkdir /dados && chown wattcheck /dados
USER wattcheck

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/')" || exit 1
CMD ["api-inicio"]
