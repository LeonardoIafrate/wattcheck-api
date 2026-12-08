import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { token } from '../api/cliente'
import { apiFalsa } from '../testes/apiFalsa'
import { abrir } from '../testes/renderizar'

const JOAO = {
  id: 1,
  cpf: '11144477735',
  email: 'joao@email.com',
  nome: 'João da Silva',
  data_nascimento: '1990-05-20',
  papel: 'cliente',
}
const CASA = {
  id: 1,
  nome: 'Casa da família Silva',
  endereco: 'Rua Celso Daniel, 12',
  uf: 'SP',
  distribuidora_id: null,
  distribuidora_nome: 'Enel SP',
  tarifa_kwh: 0.79,
  tarifa_origem: 'estado',
  sou_dono: true,
}
const tarifaDaCasa = { tarifa_kwh: 0.79, tarifa_origem: 'estado', bandeira: 'verde', adicional_bandeira_kwh: 0 }
const linha = (id: number, nome: string, kwh: number) => ({
  eletrodomestico_id: id,
  nome,
  marca: 'Marca',
  modelo: `M${id}`,
  eficiencia: 'A',
  potencia_w: 100,
  horas_por_dia: 1,
  dias: 30,
  consumo_kwh: kwh,
  custo_reais: kwh * 0.79,
  ...tarifaDaCasa,
})

function logado(rotas: Parameters<typeof apiFalsa>[0] = {}) {
  token.salvar('token')
  return apiFalsa({
    'GET /usuarios/me': { corpo: JOAO },
    'GET /residencias': { corpo: [CASA] },
    'GET /convites': { corpo: [] },
    'GET /residencias/1': { corpo: CASA },
    'GET /residencias/1/membros': { corpo: [{ usuario_id: 1, nome: 'João da Silva', dono: true }] },
    'GET /residencias/1/contas-de-luz': { corpo: [] },
    'GET /residencias/1/eletrodomesticos': {
      corpo: [
        {
          id: 1,
          nome: 'Chuveiro',
          marca: 'Marca',
          modelo: 'M1',
          eficiencia: 'E',
          potencia_w: 6800,
          horas_uso_dia: 0.5,
          residencia_id: 1,
        },
        {
          id: 2,
          nome: 'Geladeira',
          marca: 'Marca',
          modelo: 'M2',
          eficiencia: 'A',
          potencia_w: 75,
          horas_uso_dia: 24,
          residencia_id: 1,
        },
        {
          id: 3,
          nome: 'Furadeira',
          marca: 'Marca',
          modelo: 'M3',
          eficiencia: 'A',
          potencia_w: 500,
          horas_uso_dia: null,
          residencia_id: 1,
        },
      ],
    },
    ...rotas,
  })
}

describe('login', () => {
  it('mostra o erro da API e não entra com senha errada', async () => {
    apiFalsa({ 'POST /auth/login': { status: 401, corpo: { detail: 'E-mail ou senha incorretos' } } })
    abrir('/entrar')
    await userEvent.type(screen.getByLabelText('E-mail'), 'joao@email.com')
    await userEvent.type(screen.getByLabelText('Senha'), 'Errada@123')
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha incorretos')
    expect(token.ler()).toBeNull()
  })

  it('o olho mostra e esconde a senha', async () => {
    abrir('/entrar')
    const senha = screen.getByLabelText('Senha')
    expect(senha).toHaveAttribute('type', 'password')
    await userEvent.click(screen.getByRole('button', { name: 'Mostrar senha' }))
    expect(senha).toHaveAttribute('type', 'text')
    await userEvent.click(screen.getByRole('button', { name: 'Esconder senha' }))
    expect(senha).toHaveAttribute('type', 'password')
  })

  describe('site de demonstração', () => {
    afterEach(() => vi.unstubAllEnvs())

    it('mostra a conta de demonstração e preenche o formulário', async () => {
      vi.stubEnv('VITE_CONTA_DEMO', 'demo@email.com:Senha@123')
      abrir('/entrar')
      await userEvent.click(screen.getByRole('button', { name: 'Preencher' }))
      expect(screen.getByLabelText('E-mail')).toHaveValue('demo@email.com')
      expect(screen.getByLabelText('Senha')).toHaveValue('Senha@123')
    })

    it('sem a variável, não mostra nada', () => {
      abrir('/entrar')
      expect(screen.queryByRole('button', { name: 'Preencher' })).not.toBeInTheDocument()
    })
  })

  it('quem não está logado vai para o login', async () => {
    abrir('/casas/1')
    expect(await screen.findByRole('heading', { name: /Entre para ver/ })).toBeInTheDocument()
  })
})

describe('painel', () => {
  it('mostra a conta do mês e avisa dos aparelhos sem horas de uso', async () => {
    logado({
      'GET /residencias/1/consumo': {
        corpo: {
          residencia_id: 1,
          dias: 30,
          consumo_total_kwh: 156,
          custo_total_reais: 123.24,
          custo_bandeira_reais: 0,
          aparelhos: [linha(1, 'Chuveiro', 102), linha(2, 'Geladeira', 54)],
          sem_horas_de_uso: [3],
          ...tarifaDaCasa,
        },
      },
    })
    abrir('/casas/1')
    expect(await screen.findByRole('heading', { name: 'Casa da família Silva' })).toBeInTheDocument()
    expect(await screen.findByText('R$ 123,24')).toBeInTheDocument()
    const tabela = screen.getByRole('table')
    expect(within(tabela).getAllByRole('row')).toHaveLength(3)
    expect(screen.getByText(/Fora da conta/)).toHaveTextContent('Furadeira')
  })

  it('pede a busca, a ordem e a bandeira para a API', async () => {
    const chamadas = logado({
      'GET /residencias/1/consumo': (url) => ({
        corpo: {
          residencia_id: 1,
          dias: 30,
          consumo_total_kwh: 54,
          custo_total_reais: 42.66,
          custo_bandeira_reais: 0,
          aparelhos: url.searchParams.get('busca')
            ? [linha(2, 'Geladeira', 54)]
            : [linha(1, 'Chuveiro', 102), linha(2, 'Geladeira', 54)],
          sem_horas_de_uso: [],
          ...tarifaDaCasa,
        },
      }),
    })
    abrir('/casas/1')
    await screen.findByText('Chuveiro')
    await userEvent.type(screen.getByPlaceholderText(/Buscar/), 'gela')
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Ordenar' }), 'Nome (A a Z)')
    await userEvent.click(screen.getByRole('button', { name: /Amarela/ }))
    await waitFor(() => expect(screen.queryByText('Chuveiro')).not.toBeInTheDocument())
    const consumo = chamadas.filter((c) => c.caminho.startsWith('/residencias/1/consumo')).at(-1)!
    expect(consumo.caminho).toContain('busca=gela')
    expect(consumo.caminho).toContain('ordem=nome')
    expect(consumo.caminho).toContain('direcao=asc')
    expect(consumo.caminho).toContain('bandeira=amarela')
  })
})

describe('conta de luz', () => {
  it('registra o mês e mostra a diferença', async () => {
    const contas: unknown[] = []
    logado({
      'GET /residencias/1/contas-de-luz': () => ({ corpo: contas }),
      'POST /residencias/1/contas-de-luz': (_, init) => {
        const dados = JSON.parse(String(init.body))
        expect(dados).toMatchObject({ kwh: 200.5, valor_reais: 170 })
        contas.push({
          mes: dados.mes,
          dias: 30,
          kwh: 200.5,
          valor_reais: 170,
          tarifa_paga_kwh: 0.8479,
          estimado_kwh: 156,
          diferenca_kwh: 44.5,
          diferenca_pct: 22.2,
        })
        return { status: 201, corpo: contas[0] }
      },
    })
    abrir('/casas/1/contas-de-luz')
    await userEvent.type(await screen.findByLabelText('Consumo'), '200,5')
    await userEvent.type(screen.getByLabelText('Valor total (opcional)'), '170')
    await userEvent.click(screen.getByRole('button', { name: 'Registrar' }))
    expect(await screen.findByText('+22,2%')).toBeInTheDocument()
  })
})
