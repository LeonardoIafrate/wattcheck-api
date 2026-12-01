// Quem está logado: o token fica no localStorage e os dados vêm de /usuarios/me

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { auth, conta } from './api'
import { quandoLoginExpirar, token } from './api/cliente'
import { Contexto } from './sessao-contexto'

export function ProvedorSessao({ children }: { children: ReactNode }) {
  const cliente = useQueryClient()
  const [temToken, setTemToken] = useState(() => token.ler() !== null)

  const { data: usuario, isLoading } = useQuery({
    queryKey: ['eu'],
    queryFn: conta.minha,
    enabled: temToken,
    staleTime: 5 * 60_000,
  })

  const sair = useCallback(() => {
    token.apagar()
    setTemToken(false)
    cliente.clear()
  }, [cliente])

  useEffect(() => quandoLoginExpirar(sair), [sair])

  const entrar = useCallback(
    async (email: string, senha: string) => {
      const { access_token } = await auth.entrar(email, senha)
      token.salvar(access_token)
      cliente.clear()
      setTemToken(true)
    },
    [cliente],
  )

  const valor = useMemo(
    () => ({ usuario, carregando: temToken && isLoading, logado: temToken, entrar, sair }),
    [usuario, temToken, isLoading, entrar, sair],
  )
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}
