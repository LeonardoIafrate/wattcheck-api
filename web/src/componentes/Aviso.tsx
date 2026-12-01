import type { ReactNode } from 'react'
import { ErroApi } from '../api/cliente'
import { Icone } from './Icone'

export function Aviso({ tipo = 'info', children }: { tipo?: 'info' | 'erro' | 'ok' | 'atencao'; children: ReactNode }) {
  return (
    <div className={`note note--${tipo}`} role={tipo === 'erro' ? 'alert' : 'status'}>
      <Icone nome="info" />
      <div>{children}</div>
    </div>
  )
}

/** Mostra a mensagem de um erro da API (ou nada, se não houver erro). */
export function ErroDaApi({ erro }: { erro: unknown }) {
  if (!erro) return null
  const mensagem = erro instanceof ErroApi ? erro.message : 'Algo deu errado. Tente de novo.'
  return <Aviso tipo="erro">{mensagem}</Aviso>
}

export function Carregando({ texto = 'Carregando…' }: { texto?: string }) {
  return (
    <p className="carregando" role="status">
      {texto}
    </p>
  )
}
