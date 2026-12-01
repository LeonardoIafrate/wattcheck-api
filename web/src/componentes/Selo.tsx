import type { Eficiencia } from '../api/tipos'

/** Etiqueta de eficiência do Inmetro: verde nos melhores selos, laranja nos piores. */
export function Selo({ selo, pequeno = false }: { selo: Eficiencia | string; pequeno?: boolean }) {
  const faixa = selo.startsWith('A') ? 'a' : selo === 'B' || selo === 'C' ? 'b' : 'e'
  return (
    <span className={`selo selo--${faixa}${pequeno ? ' selo--sm' : ''}`} title={`Selo ${selo}`}>
      {selo}
    </span>
  )
}
