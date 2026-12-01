// Números, datas e horas no jeito brasileiro

const reais = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

export const brl = (valor: number) => reais.format(valor)

export const numero = (valor: number, casas = 1) =>
  valor.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })

export const kwh = (valor: number) => `${numero(valor)} kWh`

export const watts = (valor: number) => `${valor.toLocaleString('pt-BR', { maximumFractionDigits: 0 })} W`

export const tarifa = (valor: number) =>
  valor.toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL',
    minimumFractionDigits: 2,
    maximumFractionDigits: 4,
  })

/** 0.5 -> "30 min/dia", 1.5 -> "1 h 30 min/dia", 24 -> "24 h/dia" */
export function usoPorDia(horas: number | null): string {
  if (horas === null) return 'Sem horas de uso'
  const total = Math.round(horas * 60)
  const h = Math.floor(total / 60)
  const min = total % 60
  if (h === 0) return `${min} min/dia`
  return min ? `${h} h ${min} min/dia` : `${h} h/dia`
}

const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro',
]

/** "2026-11" -> "novembro de 2026" */
export function nomeDoMes(mes: string): string {
  const [ano, m] = mes.split('-').map(Number)
  return `${MESES[m - 1]} de ${ano}`
}

/** O mês atual no formato da API: "2026-12" */
export function mesAtual(hoje = new Date()): string {
  return `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`
}

/** "2026-11-30T10:00:00" -> "30/11/2026" */
export const data = (iso: string) => new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString('pt-BR')

export function iniciais(nome: string): string {
  const partes = nome.trim().split(/\s+/)
  const ultima = partes.length > 1 ? partes[partes.length - 1][0] : ''
  return (partes[0][0] + ultima).toUpperCase()
}
