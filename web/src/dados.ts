// Listas fixas usadas nas telas

import type { Direcao, Ordem } from './api/tipos'

export const UFS = [
  'AC',
  'AL',
  'AM',
  'AP',
  'BA',
  'CE',
  'DF',
  'ES',
  'GO',
  'MA',
  'MG',
  'MS',
  'MT',
  'PA',
  'PB',
  'PE',
  'PI',
  'PR',
  'RJ',
  'RN',
  'RO',
  'RR',
  'RS',
  'SC',
  'SE',
  'SP',
  'TO',
]

/** As ordens da lista de aparelhos, cada uma com o par ordem/direção que a API entende. */
export const ORDENS: { id: string; nome: string; ordem: Ordem; direcao: Direcao }[] = [
  { id: 'gasto-desc', nome: 'Maior gasto primeiro', ordem: 'consumo', direcao: 'desc' },
  { id: 'gasto-asc', nome: 'Menor gasto primeiro', ordem: 'consumo', direcao: 'asc' },
  { id: 'uso-desc', nome: 'Mais horas de uso', ordem: 'uso', direcao: 'desc' },
  { id: 'nome-asc', nome: 'Nome (A a Z)', ordem: 'nome', direcao: 'asc' },
  { id: 'selo-asc', nome: 'Selo (A+++ a G)', ordem: 'selo', direcao: 'asc' },
  { id: 'selo-desc', nome: 'Selo (G a A+++)', ordem: 'selo', direcao: 'desc' },
  { id: 'cadastro-desc', nome: 'Cadastrados por último', ordem: 'cadastro', direcao: 'desc' },
]
