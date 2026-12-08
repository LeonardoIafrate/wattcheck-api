#!/bin/sh
# Sobe a demonstração: prepara o banco, cria os dados fictícios e liga o site na porta da Render.
set -e

python -m scripts.atualizar_banco
case "${DADOS_INICIAIS:-vazio}" in
  completo) python -m scripts.popular_completo ;;
  exemplo) python -m scripts.popular_banco ;;
esac

# --proxy-headers: o IP de quem acessa vem no X-Forwarded-For do proxy da Render,
# e é ele que a trava de login por IP usa
exec uvicorn servidor:app --host 0.0.0.0 --port "${PORT:-10000}" \
  --proxy-headers --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-*}"
