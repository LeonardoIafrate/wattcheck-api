import { useEffect, useState } from 'react'

/** Devolve o valor só depois de `ms` sem mudanças: a busca não chama a API a cada letra. */
export function useAtrasado<T>(valor: T, ms = 300): T {
  const [atrasado, setAtrasado] = useState(valor)
  useEffect(() => {
    const t = setTimeout(() => setAtrasado(valor), ms)
    return () => clearTimeout(t)
  }, [valor, ms])
  return atrasado
}

/** O id numérico de um parâmetro da rota, como :casaId. */
export const idDaRota = (valor: string | undefined) => Number(valor) || 0
