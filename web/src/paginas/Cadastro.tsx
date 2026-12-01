import { useMutation } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { auth } from '../api'
import { ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { MolduraLogin } from '../componentes/MolduraLogin'
import { RegrasSenha } from '../componentes/RegrasSenha'
import { useSessao } from '../sessao-contexto'

export default function Cadastro() {
  const { entrar, logado } = useSessao()
  const navegar = useNavigate()
  const [dados, setDados] = useState({ nome: '', cpf: '', data_nascimento: '', email: '', senha: '' })
  const mudar = (campo: keyof typeof dados) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setDados({ ...dados, [campo]: e.target.value })

  const criar = useMutation({
    mutationFn: async () => {
      await auth.registrar(dados)
      await entrar(dados.email, dados.senha)
    },
    onSuccess: () => navegar('/casas', { replace: true }),
  })
  const erros = camposComErro(criar.error)

  if (logado && !criar.isPending) return <Navigate to="/" replace />

  function enviar(e: FormEvent) {
    e.preventDefault()
    criar.mutate()
  }

  return (
    <MolduraLogin titulo="Crie sua conta e cadastre a sua casa">
      <form className="form form--2" onSubmit={enviar} noValidate>
        <div className="field--full">
          <Campo
            rotulo="Nome completo"
            autoComplete="name"
            value={dados.nome}
            onChange={mudar('nome')}
            erro={erros.nome}
          />
        </div>
        <Campo
          rotulo="CPF"
          inputMode="numeric"
          placeholder="000.000.000-00"
          value={dados.cpf}
          onChange={mudar('cpf')}
          erro={erros.cpf}
        />
        <Campo
          rotulo="Data de nascimento"
          type="date"
          value={dados.data_nascimento}
          onChange={mudar('data_nascimento')}
          erro={erros.data_nascimento}
          ajuda="18 anos ou mais"
        />
        <div className="field--full">
          <Campo
            rotulo="E-mail"
            type="email"
            autoComplete="email"
            value={dados.email}
            onChange={mudar('email')}
            erro={erros.email}
          />
        </div>
        <div className="field--full">
          <Campo
            rotulo="Senha"
            type="password"
            autoComplete="new-password"
            value={dados.senha}
            onChange={mudar('senha')}
            erro={erros.senha}
          />
          <RegrasSenha senha={dados.senha} />
        </div>
        <div className="field--full">
          <ErroDaApi erro={criar.error} />
        </div>
        <div className="btn-row field--full">
          <button className="btn btn--primary" disabled={criar.isPending}>
            {criar.isPending ? 'Criando…' : 'Criar conta'}
          </button>
        </div>
      </form>
      <p className="muted">
        Já tem conta? <Link to="/entrar">Entre</Link>
      </p>
    </MolduraLogin>
  )
}
