#!/bin/sh
# Sobe a API no container: atualiza o banco, cria os dados iniciais (se pedido) e liga o uvicorn.
set -e

python -m scripts.atualizar_banco

# DADOS_INICIAIS: completo (banco cheio), exemplo (uma família) ou vazio.
# Os dois scripts não fazem nada se o banco já tiver contas, então reiniciar é seguro.
case "${DADOS_INICIAIS:-vazio}" in
  completo) python -m scripts.popular_completo ;;
  exemplo) python -m scripts.popular_banco ;;
esac

# --proxy-headers: o IP do login (trava por IP) vem do X-Forwarded-For que o nginx manda.
# Só confia nesse cabeçalho vindo dos IPs em FORWARDED_ALLOW_IPS.
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --root-path "${ROOT_PATH:-}"
