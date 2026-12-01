import { describe, expect, it, vi } from 'vitest'
import { apiFalsa } from '../testes/apiFalsa'
import { chamar, ErroApi, lerErro, quandoLoginExpirar, token } from './cliente'

describe('lerErro', () => {
  it('usa o texto do detail', () => {
    expect(lerErro(409, { detail: 'Já existe' }).message).toBe('Já existe')
  })

  it('separa os erros de validação por campo', () => {
    const erro = lerErro(422, {
      detail: [
        { loc: ['body', 'cpf'], msg: 'Value error, CPF inválido' },
        { loc: ['body', 'senha'], msg: 'Value error, A senha precisa ter um número' },
      ],
    })
    expect(erro.campos).toEqual({ cpf: 'CPF inválido', senha: 'A senha precisa ter um número' })
  })
})

describe('chamar', () => {
  it('manda o token salvo e devolve o JSON', async () => {
    token.salvar('abc')
    const chamadas = apiFalsa({ 'GET /residencias': { corpo: [{ id: 1 }] } })
    expect(await chamar('/residencias')).toEqual([{ id: 1 }])
    expect(chamadas[0].init.headers).toMatchObject({ Authorization: 'Bearer abc' })
  })

  it('ignora parâmetros vazios na URL', async () => {
    const chamadas = apiFalsa({ 'GET /x': { corpo: {} } })
    await chamar('/x', { consulta: { busca: '', ordem: 'nome', tarifa: null } })
    expect(chamadas[0].caminho).toBe('/x?ordem=nome')
  })

  it('avisa quando o login vence', async () => {
    token.salvar('vencido')
    const venceu = vi.fn()
    quandoLoginExpirar(venceu)
    apiFalsa({ 'GET /usuarios/me': { status: 401, corpo: { detail: 'Token inválido' } } })
    await expect(chamar('/usuarios/me')).rejects.toBeInstanceOf(ErroApi)
    expect(venceu).toHaveBeenCalled()
  })

  it('explica quando a API está fora do ar', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(chamar('/residencias')).rejects.toThrow('Não foi possível falar com a API')
  })
})
