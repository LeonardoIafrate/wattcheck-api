"""Configurações lidas de variáveis de ambiente (ou do arquivo .env)."""

import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./energia.db")

# Cada casa usa a tarifa da sua distribuidora (app/dados/tarifas.json). Esta só vale para casas
# sem estado, criadas antes dessa regra. Padrão: B1 residencial da Enel SP em 2026, sem impostos.
TARIFA_KWH = float(os.getenv("TARIFA_KWH", "0.79"))

# Bandeiras tarifárias da ANEEL: quanto cada uma soma por kWh (R$ 1,885 a cada 100 kWh na amarela,
# por exemplo). Valores de 2025-2026, sem impostos. A bandeira muda todo mês; a padrão vem do .env
# e cada consulta pode pedir outra com ?bandeira=.
BANDEIRAS = {
    "verde": 0.0,
    "amarela": 0.01885,
    "vermelha1": 0.04463,
    "vermelha2": 0.07877,
}
BANDEIRA_PADRAO = os.getenv("BANDEIRA", "verde")
if BANDEIRA_PADRAO not in BANDEIRAS:
    raise ValueError(f"BANDEIRA no .env precisa ser uma destas: {', '.join(BANDEIRAS)}")

# "desenvolvimento" (padrão) ou "producao". Em produção a API não sobe com a chave de exemplo.
AMBIENTE = os.getenv("AMBIENTE", "desenvolvimento")
if AMBIENTE not in ("desenvolvimento", "producao"):
    raise ValueError("AMBIENTE no .env precisa ser desenvolvimento ou producao")

# Chave usada para assinar os tokens de login (JWT). O valor padrão só serve para rodar o
# projeto localmente: com ele, qualquer pessoa conseguiria criar um token válido.
CHAVE_EXEMPLO = "troque-esta-chave-no-arquivo-env"
CHAVE_MINIMA = 32
SECRET_KEY = os.getenv("SECRET_KEY", CHAVE_EXEMPLO)


def conferir_chave(ambiente: str, chave: str) -> None:
    """Em produção, recusa a chave de exemplo e chaves curtas demais."""
    if ambiente != "producao":
        return
    if chave == CHAVE_EXEMPLO:
        raise ValueError("Defina uma SECRET_KEY própria no .env para rodar em produção")
    if len(chave) < CHAVE_MINIMA:
        raise ValueError(f"A SECRET_KEY precisa ter pelo menos {CHAVE_MINIMA} caracteres em produção")


conferir_chave(AMBIENTE, SECRET_KEY)

TOKEN_EXPIRA_MINUTOS = int(os.getenv("TOKEN_EXPIRA_MINUTOS", "60"))

# Depois de LOGIN_MAX_TENTATIVAS senhas erradas seguidas, o login da conta trava por
# LOGIN_TRAVA_MINUTOS, mesmo com a senha certa. Um login certo zera a contagem.
LOGIN_MAX_TENTATIVAS = int(os.getenv("LOGIN_MAX_TENTATIVAS", "5"))
LOGIN_TRAVA_MINUTOS = int(os.getenv("LOGIN_TRAVA_MINUTOS", "15"))

# "Esqueci minha senha": o link aponta para o front e vale REDEFINICAO_MINUTOS
FRONT_URL = os.getenv("FRONT_URL", "http://localhost:5173").rstrip("/")
REDEFINICAO_MINUTOS = int(os.getenv("REDEFINICAO_MINUTOS", "30"))

# E-mail do "esqueci minha senha", pela Brevo (BREVO_API_KEY) ou pela Resend (RESEND_API_KEY).
# Sem nenhuma chave, o link só aparece no log da API.
# - Brevo: o remetente pode ser qualquer e-mail seu confirmado em Senders (um Gmail, por exemplo)
#   e entrega para qualquer pessoa, sem domínio próprio. Grátis até 300 e-mails por dia.
# - Resend: o remetente de teste onboarding@resend.dev só entrega no e-mail da sua conta de lá;
#   para mandar para qualquer pessoa, é preciso verificar um domínio.
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "")
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
EMAIL_REMETENTE = os.getenv("EMAIL_REMETENTE", "WattCheck <onboarding@resend.dev>")

# Limite por IP, somando todos os e-mails: LOGIN_IP_MAX_FALHAS senhas erradas em
# LOGIN_IP_JANELA_MINUTOS deixam o IP LOGIN_IP_TRAVA_MINUTOS sem tentar login (429).
LOGIN_IP_MAX_FALHAS = int(os.getenv("LOGIN_IP_MAX_FALHAS", "20"))
LOGIN_IP_JANELA_MINUTOS = int(os.getenv("LOGIN_IP_JANELA_MINUTOS", "15"))
LOGIN_IP_TRAVA_MINUTOS = int(os.getenv("LOGIN_IP_TRAVA_MINUTOS", "15"))

# Custo do bcrypt. 12 é um bom padrão. Os testes usam 4 para rodar mais rápido.
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))

# Sites que podem chamar a API pelo navegador (o front), separados por vírgula.
# O padrão libera o front rodando localmente com o Vite.
CORS_ORIGENS = [
    origem.strip().rstrip("/")
    for origem in os.getenv("CORS_ORIGENS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origem.strip()
]
