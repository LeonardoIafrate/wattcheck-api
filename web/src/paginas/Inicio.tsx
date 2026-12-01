import { useQuery } from '@tanstack/react-query'
import { Navigate } from 'react-router-dom'
import { casas } from '../api'
import { Carregando } from '../componentes/Aviso'
import { ultimaCasa } from '../locais'

/** Abre a última casa vista, ou a lista de casas se não houver nenhuma. */
export default function Inicio() {
  const lista = useQuery({ queryKey: ['casas'], queryFn: casas.listar })
  if (lista.isLoading) return <Carregando />
  const ultima = ultimaCasa.ler()
  const casa = lista.data?.find((c) => c.id === ultima) ?? lista.data?.[0]
  return <Navigate to={casa ? `/casas/${casa.id}` : '/casas'} replace />
}
