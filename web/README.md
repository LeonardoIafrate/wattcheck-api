# WattCheck: front

O front do WattCheck, em React com TypeScript. Ele usa a API desta mesma pasta-mãe e não guarda dado nenhum: tudo vem das rotas da API, com o token de login no `localStorage`.

## Como rodar

Com a API rodando em `http://localhost:8000`:

```bash
npm install
npm run dev
```

Abra http://localhost:5173. Para usar outra API, copie `.env.example` para `.env` e ajuste `VITE_API_URL`. A API só aceita o front nos endereços de `CORS_ORIGENS` (o padrão já libera o `localhost:5173`).

| Comando | O que faz |
|---|---|
| `npm run dev` | Servidor de desenvolvimento com recarga automática |
| `npm test` | Testes com Vitest e Testing Library |
| `npm run lint` | oxlint e Prettier |
| `npm run build` | Confere os tipos e gera a versão final em `dist/` |

## Telas

| Rota | Tela |
|---|---|
| `/entrar`, `/cadastro` | Login e criação de conta, com as regras de senha conferidas enquanto a pessoa digita |
| `/esqueci-senha`, `/redefinir-senha?codigo=` | Pedido do link e troca da senha (o link aparece no terminal da API) |
| `/casas` | As casas da pessoa e o cadastro de uma nova, com estado e distribuidora |
| `/casas/:id` | Painel: conta estimada do mês, bandeira tarifária, aparelhos com busca e ordenação, família e última conta de luz |
| `/casas/:id/aparelhos/novo`, `/aparelhos/:id` | Cadastro, edição e custo de um aparelho, passo a passo |
| `/casas/:id/familia` | Membros, convites enviados, passar a casa e sair da família |
| `/casas/:id/contas-de-luz` | A conta de cada mês comparada com a soma dos aparelhos |
| `/casas/:id/ajustes` | Dados da casa e exclusão (só o dono) |
| `/convites` | Convites recebidos |
| `/calculadora` | Potência a partir do consumo da etiqueta |
| `/conta` | Dados pessoais, troca de senha e exclusão da conta |
| `/admin` | Contas em páginas, com busca, bloqueio e novos admins (só admin) |

A busca, a ordem e a bandeira do painel ficam na URL (`/casas/1?busca=gela&ordem=nome-asc&bandeira=amarela`), então dá para compartilhar ou voltar para a mesma lista. Quem filtra e ordena é a API.

## Estrutura

```
src/
  api/          tipos da API, cliente HTTP (token, erros em português) e um atalho por rota
  componentes/  menu, formulários de casa e aparelho, campos, avisos, diálogo de confirmação
  paginas/      uma tela por arquivo, e os testes das telas
  testes/       API falsa e o app montado para os testes
  formato.ts    reais, kWh, horas de uso e meses no padrão brasileiro
  sessao.tsx    quem está logado
  estilos.css   cores, tipografia e componentes (os mesmos da prévia)
```
