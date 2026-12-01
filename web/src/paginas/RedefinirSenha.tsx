import { useMutation } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { auth } from '../api'
import { ErroApi } from '../api/cliente'
import { Aviso, ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { MolduraLogin } from '../componentes/MolduraLogin'
import { RegrasSenha } from '../componentes/RegrasSenha'

export default function RedefinirSenha() {
  const [parametros] = useSearchParams()
  const codigo = parametros.get('codigo') ?? ''
  const navegar = useNavigate()
  const [senha, setSenha] = useState('')
  const [confirmacao, setConfirmacao] = useState('')
  const [diferentes, setDiferentes] = useState(false)

  const redefinir = useMutation({
    mutationFn: () => auth.redefinirSenha(codigo, senha),
    onSuccess: () => navegar('/entrar', { replace: true, state: { aviso: 'Senha alterada. Entre com a senha nova.' } }),
  })
  const linkRuim = redefinir.error instanceof ErroApi && redefinir.error.status === 400

  function enviar(e: FormEvent) {
    e.preventDefault()
    setDiferentes(senha !== confirmacao)
    if (senha === confirmacao) redefinir.mutate()
  }

  if (!codigo || linkRuim) {
    return (
      <MolduraLogin titulo="Este link não vale mais">
        <Aviso tipo="erro">O link é inválido, já foi usado ou passou dos 30 minutos.</Aviso>
        <div className="btn-row">
          <Link className="btn btn--primary" to="/esqueci-senha">
            Pedir outro link
          </Link>
        </div>
      </MolduraLogin>
    )
  }

  return (
    <MolduraLogin titulo="Crie uma senha nova">
      <form className="form" onSubmit={enviar} noValidate>
        <div>
          <Campo
            rotulo="Nova senha"
            type="password"
            autoComplete="new-password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            erro={camposComErro(redefinir.error).nova_senha}
          />
          <RegrasSenha senha={senha} />
        </div>
        <Campo
          rotulo="Confirme a nova senha"
          type="password"
          autoComplete="new-password"
          value={confirmacao}
          onChange={(e) => setConfirmacao(e.target.value)}
          erro={diferentes ? 'As senhas não são iguais' : undefined}
        />
        <ErroDaApi erro={redefinir.error} />
        <div className="btn-row">
          <button className="btn btn--primary" disabled={redefinir.isPending}>
            Salvar senha nova
          </button>
        </div>
      </form>
    </MolduraLogin>
  )
}
