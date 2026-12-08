import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { MolduraLogin } from '../componentes/MolduraLogin'
import { useSessao } from '../sessao-contexto'

/** Conta mostrada na tela de login quando o site é uma demonstração (VITE_CONTA_DEMO=email:senha). */
function contaDemo() {
  const valor: string = import.meta.env.VITE_CONTA_DEMO ?? ''
  const separador = valor.indexOf(':')
  if (separador < 1) return null
  return { email: valor.slice(0, separador), senha: valor.slice(separador + 1) }
}

export default function Entrar() {
  const { entrar, logado } = useSessao()
  const navegar = useNavigate()
  const local = useLocation()
  const destino = (local.state as { de?: string } | null)?.de ?? '/'
  const aviso = (local.state as { aviso?: string } | null)?.aviso
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const demo = contaDemo()

  const login = useMutation({
    mutationFn: () => entrar(email, senha),
    onSuccess: () => navegar(destino, { replace: true }),
  })

  if (logado && !login.isPending) return <Navigate to={destino} replace />

  function enviar(e: FormEvent) {
    e.preventDefault()
    login.mutate()
  }

  return (
    <MolduraLogin titulo="Entre para ver a conta de luz da sua casa">
      {aviso && <p className="note note--ok">{aviso}</p>}
      {demo && (
        <div className="note note--ok">
          <p>
            Este é um site de demonstração, com dados fictícios que voltam ao original de tempos em tempos. Entre com{' '}
            <strong>{demo.email}</strong> e a senha <strong>{demo.senha}</strong>.
          </p>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => {
              setEmail(demo.email)
              setSenha(demo.senha)
            }}
          >
            Preencher
          </button>
        </div>
      )}
      <form className="form" onSubmit={enviar}>
        <Campo
          rotulo="E-mail"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Campo
          rotulo="Senha"
          type="password"
          autoComplete="current-password"
          required
          value={senha}
          onChange={(e) => setSenha(e.target.value)}
        />
        <ErroDaApi erro={login.error} />
        <div className="btn-row">
          <button className="btn btn--primary" disabled={login.isPending}>
            {login.isPending ? 'Entrando…' : 'Entrar'}
          </button>
          <Link to="/esqueci-senha">Esqueci minha senha</Link>
        </div>
      </form>
      <p className="muted">
        Ainda não tem conta? <Link to="/cadastro">Crie a sua</Link>
      </p>
    </MolduraLogin>
  )
}
