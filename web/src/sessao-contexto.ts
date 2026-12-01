import { createContext, useContext } from 'react'
import type { Usuario } from './api/tipos'

export interface Sessao {
  usuario: Usuario | undefined
  carregando: boolean
  logado: boolean
  entrar: (email: string, senha: string) => Promise<void>
  sair: () => void
}

export const Contexto = createContext<Sessao | null>(null)

export function useSessao(): Sessao {
  const sessao = useContext(Contexto)
  if (!sessao) throw new Error('useSessao precisa estar dentro de <ProvedorSessao>')
  return sessao
}
