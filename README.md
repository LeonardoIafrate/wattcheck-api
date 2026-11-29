# Energia Residencial API

API REST para descobrir quanto cada eletrodoméstico da casa custa por dia ou por mês e quais aparelhos pesam mais na conta de luz.

Você cadastra o cliente e os aparelhos dele, com potência e tempo médio de uso. A API calcula o consumo em kWh e o custo em reais de cada aparelho e da casa inteira, do mais caro para o mais barato.

![Endpoints no Swagger](docs/swagger.png)

## Tecnologias

- **Python 3.11+** e **FastAPI**
- **SQLAlchemy 2** com **SQLite**
- **Pydantic** para validar as entradas (CPF com dígito verificador, e-mail, senha forte, data de nascimento)
- **bcrypt** para guardar as senhas dos administradores
- **pytest** com 43 testes (regras de cálculo, validações e todos os endpoints)

## Como rodar

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

python -m scripts.popular_banco   # opcional: cria uma casa de exemplo com 6 aparelhos
uvicorn app.main:app --reload
```

Abra http://127.0.0.1:8000/docs para testar pelo Swagger.

O banco `energia.db` é criado sozinho na primeira execução. Para mudar o caminho do banco ou a tarifa padrão, copie `.env.example` para `.env` e ajuste.

**Tarifa padrão:** R$ 0,79/kWh, a tarifa residencial (B1) da Enel SP em 2026. Esse valor não inclui impostos (ICMS, PIS/COFINS) nem bandeira tarifária, então a conta real sai um pouco mais cara. Para usar a tarifa da sua distribuidora, mude `TARIFA_KWH` no `.env` ou mande `?tarifa=` na consulta.

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

Os testes usam um banco SQLite em memória e não tocam no `energia.db`.

## Endpoints

| Método | Rota | O que faz |
|---|---|---|
| POST | `/clientes` | Cadastra um cliente |
| GET | `/clientes/{cpf}` | Busca um cliente (CPF com ou sem pontuação) |
| PATCH | `/clientes/{cpf}` | Altera só os campos enviados |
| DELETE | `/clientes/{cpf}` | Exclui o cliente e os aparelhos dele |
| GET | `/clientes/{cpf}/eletrodomesticos` | Lista os aparelhos do cliente |
| POST | `/clientes/{cpf}/eletrodomesticos` | Cadastra um aparelho |
| GET / PATCH / DELETE | `/eletrodomesticos/{id}` | Busca, altera ou exclui um aparelho |
| GET | `/eletrodomesticos/{id}/consumo?horas=&minutos=&dias=&tarifa=` | Consumo e custo de um aparelho |
| GET | `/clientes/{cpf}/consumo?dias=30&tarifa=` | Consumo e custo total da casa, por aparelho |
| GET | `/calculos/potencia?consumo_kwh_mes=&horas_por_dia=` | Estima a potência a partir do consumo da etiqueta |
| POST / GET / PATCH / DELETE | `/admins`, `/admins/{cpf}` | Administradores (a senha nunca volta na resposta) |

### Exemplo: chuveiro de 6.800 W ligado 40 minutos por dia

`GET /eletrodomesticos/1/consumo?horas=0&minutos=40`

```json
{
  "eletrodomestico_id": 1,
  "nome": "Chuveiro elétrico",
  "modelo": "Acqua Ultra",
  "potencia_w": 6800.0,
  "horas_por_dia": 0.6667,
  "dias": 1,
  "tarifa_kwh": 0.79,
  "consumo_kwh": 4.53,
  "custo_reais": 3.58
}
```

### Exemplo: a conta do mês da casa inteira

![Consumo da casa no Swagger](docs/consumo.gif)

`GET /clientes/11144477735/consumo` (com os dados de exemplo)

```json
{
  "cliente_cpf": "11144477735",
  "dias": 30,
  "tarifa_kwh": 0.79,
  "consumo_total_kwh": 344.1,
  "custo_total_reais": 271.84,
  "aparelhos": [
    { "nome": "Ar-condicionado 9000 BTU", "consumo_kwh": 147.6, "custo_reais": 116.6, "...": "..." },
    { "nome": "Chuveiro elétrico", "consumo_kwh": 102.0, "custo_reais": 80.58, "...": "..." }
  ],
  "sem_horas_de_uso": []
}
```

Aparelhos sem `horas_uso_dia` ficam fora do total e aparecem em `sem_horas_de_uso`, para o usuário saber que a conta está incompleta.

## Regras de cálculo

- **Consumo (kWh)** = potência (W) × horas de uso por dia × dias ÷ 1000
- **Custo (R$)** = consumo (kWh) × tarifa (R$/kWh)
- **Potência estimada (W)** = consumo mensal (kWh) × 1000 ÷ (dias × horas por dia)

As regras ficam em `app/calculos.py`, em funções sem dependência de banco, e são testadas em `tests/test_calculos.py`.

## Banco de dados

Três tabelas: `cliente`, `eletrodomestico` e `admin`. Cada eletrodoméstico pertence a um cliente (chave estrangeira com `ON DELETE CASCADE`), e um cliente não pode ter dois aparelhos com o mesmo modelo. O DDL completo está em [`docs/modelo.sql`](docs/modelo.sql).

![Diagrama do banco](docs/diagrama.png)

## Estrutura

```
app/
  main.py            cria a API e registra as rotas
  config.py          variáveis de ambiente (.env)
  database.py        conexão SQLAlchemy/SQLite
  models.py          tabelas
  schemas.py         entrada e saída da API (Pydantic)
  validacao.py       CPF, e-mail, senha, nomes
  calculos.py        regras de consumo e custo
  seguranca.py       hash de senha com bcrypt
  routers/           rotas de clientes, eletrodomésticos, consumo e admins
scripts/             dados de exemplo e geração do DDL
tests/               testes com pytest
```

## Histórico

Este projeto começou como trabalho acadêmico na FIAP (2024), feito em Python com FastAPI e Oracle. Na versão 2:

- o banco passou de Oracle para SQLite, então qualquer pessoa consegue rodar o projeto, e as credenciais saíram do código;
- as consultas SQL soltas viraram modelos do SQLAlchemy;
- bugs nas rotas de alteração foram corrigidos (o parâmetro da URL não batia com o da função e algumas exceções usavam texto no lugar do código HTTP);
- as senhas passaram a ser guardadas com bcrypt;
- a API deixou de gravar um arquivo JSON a cada consulta;
- a tarifa padrão foi atualizada de R$ 0,65 para R$ 0,79/kWh (Enel SP 2026) e pode ser configurada;
- foram incluídos as horas de uso por aparelho, o consumo total da casa, a validação real de CPF e os testes automatizados.
