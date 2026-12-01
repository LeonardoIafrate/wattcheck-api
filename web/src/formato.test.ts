import { describe, expect, it } from 'vitest'
import { brl, iniciais, kwh, mesAtual, nomeDoMes, usoPorDia } from './formato'

describe('formato', () => {
  it('mostra reais e kWh no padrão brasileiro', () => {
    expect(brl(1234.5)).toBe('R$ 1.234,50')
    expect(kwh(147.6)).toBe('147,6 kWh')
  })

  it('escreve o uso por dia em horas e minutos', () => {
    expect(usoPorDia(0.5)).toBe('30 min/dia')
    expect(usoPorDia(1.5)).toBe('1 h 30 min/dia')
    expect(usoPorDia(24)).toBe('24 h/dia')
    expect(usoPorDia(null)).toBe('Sem horas de uso')
  })

  it('dá nome aos meses e monta o mês atual no formato da API', () => {
    expect(nomeDoMes('2026-11')).toBe('novembro de 2026')
    expect(mesAtual(new Date(2026, 0, 15))).toBe('2026-01')
  })

  it('pega as iniciais do primeiro e do último nome', () => {
    expect(iniciais('Maria da Silva')).toBe('MS')
    expect(iniciais('Ana')).toBe('A')
  })
})
