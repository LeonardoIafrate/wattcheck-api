import { useMutation, useQueryClient } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { conta } from '../api'
import { Aviso, ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { Confirmar } from '../componentes/Confirmar'
import { RegrasSenha } from '../componentes/RegrasSenha'
import { useSessao } from '../sessao-contexto'

const cpfFormatado = (cpf: string) => cpf.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, '$1.$2.$3-$4')

export default function MinhaConta() {
  const { usuario, sair } = useSessao()
  const cliente = useQueryClient()
  const [dados, setDados] = useState({
    nome: usuario?.nome ?? '',
    email: usuario?.email ?? '',
    data_nascimento: usuario?.data_nascimento ?? '',
  })
  const [senhas, setSenhas] = useState({ atual: '', nova: '' })
  const [excluindo, setExcluindo] = useState(false)

  const salvar = useMutation({
    mutationFn: () => conta.alterar(dados),
    onSuccess: (novo) => cliente.setQueryData(['eu'], novo),
  })
  const trocar = useMutation({
    mutationFn: () => conta.trocarSenha(senhas.atual, senhas.nova),
    onSuccess: () => setSenhas({ atual: '', nova: '' }),
  })
  const excluir = useMutation({ mutationFn: conta.excluir, onSuccess: sair })

  if (!usuario) return null
  const errosDados = camposComErro(salvar.error)
  const errosSenha = camposComErro(trocar.error)

  return (
    <>
      <div className="top">
        <div>
          <h1>Minha conta</h1>
          <p>Seus dados pessoais. Ninguém da família nem o administrador vê o seu CPF ou a sua data de nascimento.</p>
        </div>
      </div>
      <div className="grid-2">
        <section className="box" aria-labelledby="dd-h">
          <div className="box__head">
            <div>
              <h2 id="dd-h">Dados pessoais</h2>
            </div>
          </div>
          <form
            className="box__body"
            onSubmit={(e: FormEvent) => {
              e.preventDefault()
              salvar.mutate()
            }}
            noValidate
          >
            <Campo
              rotulo="Nome completo"
              value={dados.nome}
              onChange={(e) => setDados({ ...dados, nome: e.target.value })}
              erro={errosDados.nome}
            />
            <Campo
              rotulo="E-mail"
              type="email"
              value={dados.email}
              onChange={(e) => setDados({ ...dados, email: e.target.value })}
              erro={errosDados.email}
            />
            <div className="pair">
              <Campo rotulo="CPF" value={cpfFormatado(usuario.cpf)} readOnly ajuda="O CPF não muda" />
              <Campo
                rotulo="Nascimento"
                type="date"
                value={dados.data_nascimento}
                onChange={(e) => setDados({ ...dados, data_nascimento: e.target.value })}
                erro={errosDados.data_nascimento}
              />
            </div>
            <ErroDaApi erro={Object.keys(errosDados).length ? null : salvar.error} />
            {salvar.isSuccess && <Aviso tipo="ok">Dados salvos.</Aviso>}
            <div className="btn-row">
              <button className="btn btn--primary" disabled={salvar.isPending}>
                Salvar dados
              </button>
            </div>
          </form>
        </section>

        <div className="stack">
          <section className="box" aria-labelledby="sn-h">
            <div className="box__head">
              <div>
                <h2 id="sn-h">Trocar a senha</h2>
              </div>
            </div>
            <form
              className="box__body"
              onSubmit={(e: FormEvent) => {
                e.preventDefault()
                trocar.mutate()
              }}
              noValidate
            >
              <Campo
                rotulo="Senha atual"
                type="password"
                autoComplete="current-password"
                value={senhas.atual}
                onChange={(e) => setSenhas({ ...senhas, atual: e.target.value })}
              />
              <div>
                <Campo
                  rotulo="Nova senha"
                  type="password"
                  autoComplete="new-password"
                  value={senhas.nova}
                  onChange={(e) => setSenhas({ ...senhas, nova: e.target.value })}
                  erro={errosSenha.nova_senha}
                />
                <RegrasSenha senha={senhas.nova} />
              </div>
              <ErroDaApi erro={Object.keys(errosSenha).length ? null : trocar.error} />
              {trocar.isSuccess && <Aviso tipo="ok">Senha trocada.</Aviso>}
              <div className="btn-row">
                <button className="btn btn--primary" disabled={trocar.isPending || !senhas.atual || !senhas.nova}>
                  Trocar senha
                </button>
              </div>
            </form>
          </section>

          <section className="box danger" aria-labelledby="ex-h">
            <div className="box__head">
              <div>
                <h2 id="ex-h">Excluir a conta</h2>
                <p>As casas de que você é dono passam para o membro mais antigo. Casa sem outros membros é apagada.</p>
              </div>
            </div>
            <div className="box__body">
              <div className="btn-row">
                <button className="btn btn--danger-soft" onClick={() => setExcluindo(true)}>
                  Excluir minha conta
                </button>
              </div>
            </div>
          </section>
        </div>
      </div>

      <Confirmar
        aberto={excluindo}
        titulo="Excluir a sua conta?"
        confirmar="Excluir conta"
        perigo
        ocupado={excluir.isPending}
        aoConfirmar={() => excluir.mutate()}
        aoFechar={() => setExcluindo(false)}
      >
        <p>Seus dados são apagados e você sai de todas as famílias. Não dá para desfazer.</p>
        <ErroDaApi erro={excluir.error} />
      </Confirmar>
    </>
  )
}
