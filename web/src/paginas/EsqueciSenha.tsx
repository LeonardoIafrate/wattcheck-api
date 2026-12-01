import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { auth } from '../api'
import { Aviso, ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { MolduraLogin } from '../componentes/MolduraLogin'

export default function EsqueciSenha() {
  const [email, setEmail] = useState('')
  const pedir = useMutation({ mutationFn: () => auth.esqueciSenha(email) })

  function enviar(e: FormEvent) {
    e.preventDefault()
    pedir.mutate()
  }

  return (
    <MolduraLogin titulo="Esqueceu a senha?">
      {pedir.isSuccess ? (
        <Aviso tipo="ok">
          {pedir.data.mensagem} O link vale 30 minutos. Enquanto não há envio de e-mail, ele aparece no terminal da API.
        </Aviso>
      ) : (
        <>
          <p className="muted">Informe o e-mail da sua conta e enviaremos um link para criar uma senha nova.</p>
          <form className="form" onSubmit={enviar}>
            <Campo
              rotulo="E-mail"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <ErroDaApi erro={pedir.error} />
            <div className="btn-row">
              <button className="btn btn--primary" disabled={pedir.isPending}>
                Enviar link
              </button>
            </div>
          </form>
        </>
      )}
      <p className="muted">
        <Link to="/entrar">Voltar para o login</Link>
      </p>
    </MolduraLogin>
  )
}
