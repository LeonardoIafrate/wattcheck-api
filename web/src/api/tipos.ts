// Formato dos dados da API (espelha app/schemas.py)

export type Eficiencia = 'A+++' | 'A++' | 'A+' | 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'G'
export const EFICIENCIAS: Eficiencia[] = ['A+++', 'A++', 'A+', 'A', 'B', 'C', 'D', 'E', 'F', 'G']

export type Bandeira = 'verde' | 'amarela' | 'vermelha1' | 'vermelha2'
export const BANDEIRAS: { id: Bandeira; nome: string }[] = [
  { id: 'verde', nome: 'Verde' },
  { id: 'amarela', nome: 'Amarela' },
  { id: 'vermelha1', nome: 'Vermelha 1' },
  { id: 'vermelha2', nome: 'Vermelha 2' },
]

export type TarifaOrigem = 'informada' | 'distribuidora' | 'estado' | 'padrao'

export interface Usuario {
  id: number
  cpf: string
  email: string
  nome: string
  data_nascimento: string
  papel: 'cliente' | 'admin'
}

export interface NovaConta {
  cpf: string
  email: string
  nome: string
  data_nascimento: string
  senha: string
}

export interface Residencia {
  id: number
  nome: string
  endereco: string
  uf: string | null
  distribuidora_id: string | null
  distribuidora_nome: string | null
  tarifa_kwh: number
  tarifa_origem: TarifaOrigem
  sou_dono: boolean
}

export interface ResidenciaDados {
  nome: string
  endereco: string
  uf: string
  distribuidora_id: string | null
}

export interface Distribuidora {
  id: string
  nome: string
  ufs: string[]
  tarifa_kwh: number
  vigente_ate: string
  principal: boolean
}

export interface TarifasDoEstado {
  uf: string
  atualizado_em: string
  distribuidoras: Distribuidora[]
}

export interface Membro {
  usuario_id: number
  nome: string
  dono: boolean
}

export interface Convite {
  id: number
  residencia_id: number
  residencia_nome: string
  convidado_nome: string
  status: 'pendente' | 'aceito' | 'recusado' | 'cancelado'
  criado_em: string
  respondido_em: string | null
}

export interface Aparelho {
  id: number
  nome: string
  marca: string
  modelo: string
  eficiencia: Eficiencia
  potencia_w: number
  horas_uso_dia: number | null
  residencia_id: number
}

export type AparelhoDados = Omit<Aparelho, 'id' | 'residencia_id'>

export type Ordem = 'cadastro' | 'nome' | 'uso' | 'selo' | 'consumo'
export type Direcao = 'asc' | 'desc'

interface TarifaDoCalculo {
  tarifa_kwh: number
  tarifa_origem: TarifaOrigem
  bandeira: Bandeira
  adicional_bandeira_kwh: number
}

export interface ConsumoAparelho extends TarifaDoCalculo {
  eletrodomestico_id: number
  nome: string
  marca: string
  modelo: string
  eficiencia: Eficiencia
  potencia_w: number
  horas_por_dia: number
  dias: number
  consumo_kwh: number
  custo_reais: number
}

export interface ConsumoCasa extends TarifaDoCalculo {
  residencia_id: number
  dias: number
  consumo_total_kwh: number
  custo_total_reais: number
  custo_bandeira_reais: number
  aparelhos: ConsumoAparelho[]
  sem_horas_de_uso: number[]
}

export interface ContaLuz {
  mes: string
  dias: number
  kwh: number
  valor_reais: number | null
  tarifa_paga_kwh: number | null
  estimado_kwh: number
  diferenca_kwh: number
  diferenca_pct: number
}

export interface PotenciaEstimada {
  consumo_kwh_mes: number
  horas_por_dia: number
  dias: number
  potencia_w: number
}

export interface ContaResumo {
  id: number
  nome: string
  email: string
  papel: 'cliente' | 'admin'
  ativo: boolean
}

export interface ContasPagina {
  total: number
  limit: number
  offset: number
  contas: ContaResumo[]
}
