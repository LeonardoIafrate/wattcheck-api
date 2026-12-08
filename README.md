# WattCheck: Energia Residencial

[![Testes](https://github.com/LeonardoIafrate/wattcheck-api/actions/workflows/testes.yml/badge.svg)](https://github.com/LeonardoIafrate/wattcheck-api/actions/workflows/testes.yml)

API REST para descobrir quanto cada eletrodoméstico da casa custa por dia ou por mês e quais aparelhos pesam mais na conta de luz. Quem mora junto entra na mesma "família" e compartilha a casa, sem precisar cadastrar tudo de novo.

Cada pessoa cria sua conta e entra com e-mail e senha. Ela cadastra a residência e os aparelhos, com potência e tempo médio de uso, e convida as outras pessoas da casa. A API calcula o consumo em kWh e o custo em reais de cada aparelho e da casa inteira, do mais caro para o mais barato.

O projeto tem duas partes: a **API** em FastAPI (esta pasta) e o **front** em React, na pasta [`web/`](web/).

![Painel da casa no front](docs/painel.png)

![Endpoints no Swagger](docs/swagger.png)

## Tecnologias

- **Python 3.11+** e **FastAPI**
- **SQLAlchemy 2** com **SQLite** e migrações com **Alembic**
- **JWT** (PyJWT) para o login e **bcrypt** para as senhas
- **Pydantic** para validar as entradas (CPF com dígito verificador, e-mail, senha forte, data de nascimento)
- **React 19**, **TypeScript**, **Vite**, **React Router** e **TanStack Query** no front, com **Vitest** e **Testing Library**
- **Docker** e **docker compose**: API e front sobem juntos, com o nginx servindo o front e repassando `/api`
- **pytest** com 139 testes e 98% de cobertura (cálculos, validações, login, trava de senha por e-mail e por IP, redefinição de senha, permissões, família, convites, busca, ordenação e conta de luz) e **ruff**, rodando no **GitHub Actions**

## Como rodar

### Com Docker (um comando)

Com o [Docker](https://www.docker.com/products/docker-desktop/) instalado, na pasta do projeto:

```bash
docker compose up --build
```

Abra http://localhost:8080 e entre com uma das contas do banco cheio (senha `Senha@123`), por exemplo `gabriela.souza@email.com`. A documentação da API fica em http://localhost:8080/api/docs.

- Na primeira vez, o container da API cria o banco com o [banco cheio](#banco-cheio-para-usar-o-front). Para começar vazio, rode `DADOS_INICIAIS=vazio docker compose up --build` (ou `exemplo`, para a família pequena). O banco fica no volume `dados` e sobrevive a `docker compose down`. Para zerar, use `docker compose down -v`.
- Para usar outra porta: `PORTA=3000 docker compose up`.
- O `.env` da pasta é lido pelo container da API. O caminho do banco, o endereço do front e o CORS o próprio compose define.

### Sem Docker

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

python -m scripts.popular_banco   # opcional: cria uma família de exemplo
uvicorn app.main:app --reload
```

Abra http://127.0.0.1:8000/docs. Para testar as rotas protegidas, clique em **Authorize** e entre com e-mail e senha. Com os dados de exemplo, as contas são estas (senha `Senha@123` para todas):

| E-mail | Papel |
|---|---|
| `joao@email.com` | dono da "Casa da família Silva", com 6 aparelhos |
| `maria@email.com` | membro da casa do João |
| `pedro@email.com` | convidado pelo João, com o convite pendente |
| `admin@energia.com` | administrador |

### Banco cheio para usar o front

Para navegar no front com volume de verdade, há um segundo script:

```bash
python -m scripts.popular_completo               # só roda com o banco vazio
python -m scripts.popular_completo --substituir  # guarda o banco atual como energia-antes-AAAAMMDD-HHMM.db e cria outro
```

Ele cria 82 contas (80 clientes com CPF válido, 4 delas bloqueadas, e 2 administradores), 30 casas em 12 estados, cerca de 300 aparelhos reais com marca, modelo, selo e potência, famílias de até 5 pessoas, 77 convites em todos os status e contas de luz de dezembro de 2025 a novembro de 2026, com bandeira do mês e consumo maior no verão. O sorteio usa semente fixa, então o resultado é sempre o mesmo. A senha também é `Senha@123`:

| E-mail | Papel |
|---|---|
| `gabriela.souza@email.com` | dono da "Casa dos pais Souza", em Recife, a maior família (5 pessoas) |
| `leticia.ribeiro45@email.com` | membro da casa da Gabriela |
| `lucas.carvalho@email.com` | tem um convite pendente |
| `jose.santos@email.com` | conta bloqueada (o login responde 403) |
| `admin@energia.com` | administrador, com 5 páginas de contas |

O banco `energia.db` é criado sozinho na primeira execução, e a API aplica as migrações que faltarem toda vez que sobe (veja [Banco de dados](#banco-de-dados)). Para mudar o caminho do banco, a tarifa ou a chave dos tokens, copie `.env.example` para `.env` e ajuste.

- **Chave dos tokens:** gere uma com `python -c "import secrets; print(secrets.token_urlsafe(64))"` e coloque em `SECRET_KEY`. Com `AMBIENTE=producao`, a API não sobe se a chave for a de exemplo ou tiver menos de 32 caracteres.
- **Front:** `CORS_ORIGENS` lista os endereços que podem chamar a API pelo navegador, separados por vírgula. O padrão libera o Vite local (`http://localhost:5173`).

### Front

Com a API rodando, em outro terminal:

```bash
cd web
npm install
npm run dev
```

Abra http://localhost:5173 e entre com uma das contas acima. Mais detalhes em [`web/README.md`](web/README.md).

### Primeiro administrador

Pela API, só um administrador pode criar outro. O primeiro é criado pelo terminal:

```bash
python -m scripts.criar_admin
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest
ruff check . && ruff format --check .
```

Os testes usam um banco SQLite em memória e não tocam no `energia.db`. Cada execução mostra a cobertura da API (`app/`), hoje em **98%**, e falha se ela cair abaixo de 95%. Para ver linha a linha o que falta testar, rode `pytest --cov-report=html` e abra `htmlcov/index.html`. A cada push, o GitHub Actions roda o ruff e o pytest no Python 3.11 e no 3.13 (`.github/workflows/testes.yml`).

## Quem pode fazer o quê

| | Dono da casa | Membro da família | Administrador | Outras pessoas |
|---|---|---|---|---|
| Ver e alterar os próprios dados (CPF, e-mail, nascimento) | ✓ | ✓ | ✓ | ✓ |
| Ver endereço, aparelhos e consumo da casa | ✓ | ✓ | | |
| Cadastrar, editar e excluir aparelhos | ✓ | ✓ | | |
| Alterar ou excluir a casa | ✓ | | | |
| Convidar, cancelar convite e remover membros | ✓ | | | |
| Passar a casa para outro membro | ✓ | | | |
| Sair da família | | ✓ | | |
| Ver os dados pessoais de outra pessoa | | | | |
| Listar, bloquear e excluir contas, criar admins | | | ✓ | |

- Ninguém entra numa família sem convite, e o convite só vale depois de aceito.
- Uma pessoa pode estar em mais de uma família, por exemplo a própria casa e a dos pais.
- Os membros veem só o **nome** uns dos outros. CPF, e-mail e data de nascimento nunca aparecem.
- O administrador vê só nome, e-mail, papel e status de cada conta. Ele não vê CPF, data de nascimento nem casa de ninguém.
- Para quem não é da família, a casa e os aparelhos respondem **404**, como se não existissem.
- O dono não sai da própria casa: antes, ele passa a casa para outro membro.
- Se a conta do dono for excluída, a casa passa para o membro que está na família há mais tempo. Se não houver outro membro, a casa e os aparelhos são excluídos.
- O sistema não deixa bloquear nem excluir o último administrador ativo.
- Depois de **5 senhas erradas seguidas**, o login daquele e-mail trava por **15 minutos**. Enquanto isso, até a senha certa recebe o mesmo **401** de senha errada. Um login certo zera a contagem, e o admin destrava na hora ao desbloquear a conta. Os limites ficam no `.env` (`LOGIN_MAX_TENTATIVAS` e `LOGIN_TRAVA_MINUTOS`).
- O login não revela quem tem conta: e-mails sem conta também são contados e travados (tabela `tentativa_login`), a resposta é sempre a mesma e a senha é conferida contra um hash falso, para o tempo de resposta também ser igual.
- **Limite por IP:** **20 senhas erradas em 15 minutos** vindas do mesmo IP, somando todos os e-mails, deixam esse IP **15 minutos** sem tentar login, com **429** e o cabeçalho `Retry-After`. Isso pega quem testa uma senha comum em muitas contas, o que a trava por e-mail não vê. O 429 não revela nada sobre a conta, porque vale para qualquer e-mail. Um login certo não zera o contador do IP. Os limites ficam no `.env` (`LOGIN_IP_MAX_FALHAS`, `LOGIN_IP_JANELA_MINUTOS` e `LOGIN_IP_TRAVA_MINUTOS`).
- **Esqueci minha senha:** `POST /auth/esqueci-senha` responde sempre a mesma mensagem, com ou sem conta. Se a conta existe e está ativa, gera um link para o front (`FRONT_URL/redefinir-senha?codigo=...`) que vale **30 minutos** e **uma vez só**. Pedir de novo invalida o link anterior. O banco guarda só o SHA-256 do código (tabela `redefinicao_senha`). Ainda não há envio de e-mail: o link aparece no terminal da API. Trocar a senha pelo link também destrava o login daquele e-mail.

## Endpoints

| Método | Rota | O que faz |
|---|---|---|
| POST | `/auth/registro` | Cria uma conta (sempre como cliente) |
| POST | `/auth/login` | Entra com e-mail e senha e recebe o token (fora da lista do Swagger: lá, use o botão **Authorize**) |
| POST | `/auth/esqueci-senha` | Pede o link para redefinir a senha |
| POST | `/auth/redefinir-senha` | Troca a senha com o código do link |
| GET / PATCH / DELETE | `/usuarios/me` | Mostra, altera ou exclui a própria conta |
| PUT | `/usuarios/me/senha` | Troca a senha |
| GET / POST | `/residencias` | Lista as minhas casas ou cria uma |
| GET / PATCH / DELETE | `/residencias/{id}` | Mostra, altera (inclusive estado e distribuidora) ou exclui uma casa |
| PUT | `/residencias/{id}/dono` | Passa a casa para outro membro da família (dono) |
| GET | `/residencias/{id}/membros` | Lista quem faz parte da família |
| DELETE | `/residencias/{id}/membros/{usuario_id}` | Sai da família ou remove um membro |
| GET / POST | `/residencias/{id}/convites` | Lista ou envia convites (dono) |
| GET | `/convites` | Lista os convites que recebi |
| POST | `/convites/{id}/aceitar` e `/recusar` | Responde um convite |
| DELETE | `/convites/{id}` | Cancela um convite enviado (dono) |
| GET / POST | `/residencias/{id}/eletrodomesticos?busca=&ordem=&direcao=` | Lista (com busca e ordenação) ou cadastra aparelhos da casa |
| GET / PATCH / DELETE | `/eletrodomesticos/{id}` | Busca, altera ou exclui um aparelho |
| GET | `/eletrodomesticos/{id}/consumo?horas=&minutos=&dias=&tarifa=&bandeira=` | Consumo e custo de um aparelho |
| GET | `/residencias/{id}/consumo?dias=30&tarifa=&bandeira=&busca=&ordem=&direcao=` | Consumo e custo total da casa, por aparelho, com busca e ordenação |
| GET / POST | `/residencias/{id}/contas-de-luz` | Lista as contas de luz da casa, comparadas com a estimativa, ou registra a de um mês |
| PATCH / DELETE | `/residencias/{id}/contas-de-luz/{mes}` | Corrige ou exclui a conta de um mês (`AAAA-MM`) |
| GET | `/tarifas?uf=SP` | Distribuidoras do estado e a tarifa de cada uma (sem login) |
| GET | `/calculos/potencia?consumo_kwh_mes=&horas_por_dia=` | Estima a potência a partir do consumo da etiqueta |
| POST | `/admin/admins` | Cria um administrador (só admin) |
| GET | `/admin/contas?busca=&limit=20&offset=0` | Lista as contas em páginas, com busca por nome ou e-mail (só admin) |
| PATCH / DELETE | `/admin/contas/{id}` | Bloqueia, desbloqueia ou exclui uma conta (só admin) |

### Convite para a família

![Convite aceito no Swagger](docs/convite.gif)

### A conta do mês da casa inteira

![Consumo da casa no Swagger](docs/consumo.gif)

`GET /residencias/1/consumo` (com os dados de exemplo):

```json
{
  "residencia_id": 1,
  "dias": 30,
  "tarifa_kwh": 0.79,
  "bandeira": "verde",
  "adicional_bandeira_kwh": 0.0,
  "consumo_total_kwh": 344.1,
  "custo_total_reais": 271.84,
  "custo_bandeira_reais": 0.0,
  "aparelhos": [
    { "nome": "Ar-condicionado 9000 BTU", "consumo_kwh": 147.6, "custo_reais": 116.6, "...": "..." },
    { "nome": "Chuveiro elétrico", "consumo_kwh": 102.0, "custo_reais": 80.58, "...": "..." }
  ],
  "sem_horas_de_uso": []
}
```

Aparelhos sem `horas_uso_dia` ficam fora do total e aparecem em `sem_horas_de_uso`, para o usuário saber que a conta está incompleta.

### Conta de luz × estimativa

Qualquer membro da família registra o kWh (e, se quiser, o valor) que veio na conta de luz de cada mês, um registro por mês. A API compara com o que os aparelhos cadastrados somam naquele mês, usando o número de dias dele. `GET /residencias/1/contas-de-luz` (com os dados de exemplo):

```json
[
  {
    "mes": "2026-11",
    "dias": 30,
    "kwh": 398.0,
    "valor_reais": 371.2,
    "tarifa_paga_kwh": 0.9327,
    "estimado_kwh": 344.1,
    "diferenca_kwh": 53.9,
    "diferenca_pct": 13.5
  }
]
```

Uma diferença positiva grande quer dizer que falta aparelho na lista ou que as horas de uso estão abaixo do real. `tarifa_paga_kwh` é quanto cada kWh saiu de verdade, já com impostos e bandeira. A estimativa usa os aparelhos cadastrados hoje, então mudar a lista muda a comparação dos meses antigos.

### Busca e ordem dos aparelhos

`GET /residencias/{id}/consumo` (a tabela do painel, com kWh e R$ por aparelho) e `GET /residencias/{id}/eletrodomesticos` aceitam:

- `busca`: parte do nome, da marca ou do modelo, sem diferenciar maiúsculas nem acentos (`maquina` acha "Máquina de lavar");
- `ordem`: `nome`, `uso` (horas por dia), `selo`, `consumo` (kWh, que é o mesmo que R$/mês e o peso na conta) ou `cadastro`. O padrão é `consumo` no consumo da casa e `cadastro` na lista;
- `direcao`: `asc` ou `desc`. Sem ela, `uso` e `consumo` vêm do maior para o menor e o resto em ordem crescente.

O selo crescente vai de A+++ (mais eficiente) até G. Na ordem por `uso` ou `consumo`, os aparelhos sem horas de uso ficam sempre no fim. No consumo da casa, a busca e a ordem mudam só a lista: os totais continuam sendo da casa inteira.

## Regras de cálculo

- **Consumo (kWh)** = potência (W) × horas de uso por dia × dias ÷ 1000
- **Custo (R$)** = consumo (kWh) × tarifa (R$/kWh)
- **Custo com bandeira (R$)** = consumo (kWh) × (tarifa + adicional da bandeira)
- **Potência estimada (W)** = consumo mensal (kWh) × 1000 ÷ (dias × horas por dia)

**Tarifa de cada casa:** a tarifa de energia muda de uma distribuidora para outra, e quase ninguém sabe a da sua. Por isso a casa informa o estado (`uf`) e, se quiser, a distribuidora (`distribuidora_id`), e a API usa a tarifa residencial B1 dela (TUSD + TE, sem impostos):

1. `?tarifa=` na consulta, se for informada (`tarifa_origem: "informada"`);
2. a distribuidora escolhida pela casa (`"distribuidora"`);
3. a distribuidora principal do estado, a de mais clientes (`"estado"`). Em SP, por exemplo, a Enel SP, a R$ 0,7894/kWh;
4. a `TARIFA_KWH` do `.env`, só para casas sem estado criadas antes dessa regra (`"padrao"`).

`GET /tarifas?uf=SP` lista as distribuidoras do estado com os ids e as tarifas, para o front montar a escolha. As 103 distribuidoras ficam em [`app/dados/tarifas.json`](app/dados/tarifas.json), tiradas dos dados abertos da ANEEL. Quando a ANEEL reajustar as tarifas:

```bash
python -m scripts.atualizar_tarifas --simular   # mostra o que mudaria
python -m scripts.atualizar_tarifas             # baixa o CSV da ANEEL e grava
```

O valor não inclui impostos (ICMS, PIS/COFINS), então a conta real sai um pouco mais cara.

**Bandeira tarifária:** todo mês a ANEEL define uma bandeira que soma um valor a cada kWh. A API usa os valores atuais, sem impostos:

| Bandeira | `?bandeira=` | Adicional |
|---|---|---|
| Verde | `verde` | nada |
| Amarela | `amarela` | R$ 1,885 a cada 100 kWh |
| Vermelha patamar 1 | `vermelha1` | R$ 4,463 a cada 100 kWh |
| Vermelha patamar 2 | `vermelha2` | R$ 7,877 a cada 100 kWh |

Sem `?bandeira=`, vale a do `.env` (`BANDEIRA`, padrão `verde`). O consumo da casa mostra em `custo_bandeira_reais` quanto da conta veio só da bandeira.

As regras ficam em `app/calculos.py`, em funções sem dependência de banco, e são testadas em `tests/test_calculos.py`.

## Banco de dados

Nove tabelas: `usuario`, `residencia`, `membro` (quem tem acesso a cada casa), `convite`, `eletrodomestico`, `conta_luz` (a conta de luz de cada mês), `tentativa_login` (senhas erradas seguidas por e-mail), `tentativa_ip` (senhas erradas por IP) e `redefinicao_senha` (links de esqueci minha senha). Todas as chaves estrangeiras usam `ON DELETE CASCADE`: excluir uma casa apaga os aparelhos, os vínculos, os convites e as contas de luz dela. O DDL completo está em [`docs/modelo.sql`](docs/modelo.sql).

As mudanças no banco são feitas com migrações do **Alembic**, na pasta `migracoes/`. A API aplica as que faltam sempre que sobe, e o mesmo pode ser feito pelo terminal com `python -m scripts.atualizar_banco` (ou `alembic upgrade head`). Um `energia.db` criado antes do Alembic também funciona: as colunas que faltam são criadas sem perder dados, e o banco passa a ser acompanhado pelas migrações.

Para mudar um modelo:

```bash
# 1. altere app/models.py
alembic revision --autogenerate -m "o que mudou"   # 2. gera a migração em migracoes/versions/
# 3. confira o arquivo gerado; a API aplica na próxima vez que subir
```

Um teste confere que as migrações criam exatamente o banco que os modelos descrevem, então esquecer uma migração quebra o pytest.

![Diagrama do banco](docs/diagrama.png)

## Colocando no ar

O `docker compose` já é o jeito de publicar: em qualquer servidor com Docker (uma VPS, por exemplo), basta clonar o projeto, criar o `.env` e rodar `docker compose up -d --build`. O que muda em produção:

- `.env` com `AMBIENTE=producao` e uma `SECRET_KEY` própria (a API não sobe com a chave de exemplo);
- `FRONT_URL` com o endereço público do site (é usado no link de redefinir senha e no CORS);
- HTTPS na frente, com o proxy do próprio provedor ou um Caddy/Traefik apontando para a porta do container `web`.

A trava de login por IP usa o IP real de quem acessa: o nginx manda esse IP no `X-Forwarded-For` (sobrescrevendo o que vier do navegador) e o uvicorn só confia nesse cabeçalho vindo dos IPs em `FORWARDED_ALLOW_IPS`. No compose, a API não tem porta aberta para fora e só o nginx fala com ela. Se a API rodar sem Docker atrás de outro proxy, coloque o IP desse proxy em `FORWARDED_ALLOW_IPS`.

### Demonstração grátis na Render

O `render.yaml` publica uma demonstração no plano grátis da [Render](https://render.com): front e API num serviço só, no mesmo endereço (a API fica em `/api`, a documentação em `/api/docs`). A imagem é a de `deploy/render/`.

1. Na Render, entre com o GitHub e clique em **New > Blueprint**.
2. Escolha este repositório e confirme. A Render cria o serviço `wattcheck` e gera a `SECRET_KEY` sozinha.
3. Quando terminar, abra o endereço do serviço (algo como `https://wattcheck.onrender.com`). Se for outro, troque `FRONT_URL` em **Environment**.

Como funciona a demonstração:

- O banco é SQLite dentro do container e começa com os dados de `scripts/popular_completo.py`. Cada reinício (deploy novo, ou o serviço acordando depois de 15 minutos parado) volta tudo ao original, então ninguém estraga a demonstração de vez.
- A tela de login mostra a conta de `VITE_CONTA_DEMO` (formato `email:senha`) com um botão que preenche o formulário. Sem essa variável, o aviso não aparece.
- O "esqueci minha senha" manda o link por e-mail quando há uma chave de serviço de e-mail em **Environment** (a Render bloqueia SMTP no plano grátis, então o envio é por API HTTP). Sem chave, o link aparece só nos **Logs**.
  - **Brevo** (grátis, 300 por dia, sem domínio próprio): crie a conta, confirme o seu e-mail em **Senders**, gere uma chave em **SMTP & API > API Keys** e defina `BREVO_API_KEY` e `EMAIL_REMETENTE` (por exemplo `WattCheck <seu.email@gmail.com>`). Remetente Gmail pode cair no spam.
  - **Resend**: defina `RESEND_API_KEY`. Com o remetente de teste `onboarding@resend.dev`, só entrega no e-mail da sua conta de lá; para qualquer pessoa, verifique um domínio e use um endereço dele em `EMAIL_REMETENTE`.
- No plano grátis o serviço dorme sem visitas e o primeiro acesso depois disso demora cerca de um minuto.

## Estrutura

```
app/
  main.py            cria a API e registra as rotas
  migracoes.py       aplica as migrações do Alembic (e ajusta bancos antigos)
  config.py          variáveis de ambiente (.env)
  database.py        conexão SQLAlchemy/SQLite
  models.py          tabelas
  schemas.py         entrada e saída da API (Pydantic)
  auth.py            usuário logado, admin, dono e membro da casa
  seguranca.py       bcrypt e tokens JWT
  validacao.py       CPF, e-mail, senha, nomes
  calculos.py        regras de consumo e custo
  tarifas.py         tarifa de cada casa pelo estado e pela distribuidora
  dados/tarifas.json tarifas das distribuidoras (ANEEL)
  routers/           login, conta, residências, família, aparelhos da casa, consumo, contas de luz, tarifas e administração
migracoes/           migrações do Alembic (versions/0001_tabelas_iniciais.py é o banco inicial)
docker/              script que sobe a API no container
Dockerfile           imagem da API; web/Dockerfile e web/nginx.conf montam o front
docker-compose.yml   API + front com um comando
scripts/             dados de exemplo, primeiro admin, DDL, tarifas da ANEEL e atualização do banco
tests/               testes com pytest
web/                 front em React (telas, cliente da API e testes)
```

## Histórico

Este projeto começou como trabalho acadêmico na FIAP (2024), feito em Python com FastAPI e Oracle. Na versão atual:

- o banco passou de Oracle para SQLite, então qualquer pessoa consegue rodar o projeto, e as credenciais saíram do código;
- as consultas SQL soltas viraram modelos do SQLAlchemy;
- bugs nas rotas de alteração foram corrigidos (o parâmetro da URL não batia com o da função e algumas exceções usavam texto no lugar do código HTTP);
- as senhas passaram a ser guardadas com bcrypt;
- a API deixou de gravar um arquivo JSON a cada consulta;
- a tarifa fixa de R$ 0,65/kWh deu lugar à tarifa da distribuidora de cada casa (ANEEL), com bandeira tarifária;
- foram incluídos login com JWT, permissões por papel, a família com convites, as horas de uso por aparelho, o consumo total da casa, a validação real de CPF e os testes automatizados.
