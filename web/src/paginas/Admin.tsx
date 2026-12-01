import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { admin } from '../api'
import type { ContaResumo } from '../api/tipos'
import { Aviso, ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { Confirmar } from '../componentes/Confirmar'
import { RegrasSenha } from '../componentes/RegrasSenha'
import { useAtrasado } from '../hooks'
import { useSessao } from '../sessao-contexto'

const POR_PAGINA = 20
const VAZIO = { nome: '', cpf: '', data_nascimento: '', email: '', senha: '' }

export default function Admin() {
  const { usuario } = useSessao()
  const cliente = useQueryClient()
  const [busca, setBusca] = useState('')
  const [pagina, setPagina] = useState(0)
  const [excluindo, setExcluindo] = useState<ContaResumo | null>(null)
  const [novo, setNovo] = useState(VAZIO)
  const buscaAtrasada = useAtrasado(busca.trim())

  const contas = useQuery({
    queryKey: ['admin', 'contas', buscaAtrasada, pagina],
    queryFn: () => admin.contas(buscaAtrasada, POR_PAGINA, pagina * POR_PAGINA),
    placeholderData: keepPreviousData,
    enabled: usuario?.papel === 'admin',
  })
  const atualizar = () => cliente.invalidateQueries({ queryKey: ['admin', 'contas'] })
  const status = useMutation({
    mutationFn: ({ id, ativo }: { id: number; ativo: boolean }) => admin.alterarStatus(id, ativo),
    onSuccess: atualizar,
  })
  const excluir = useMutation({
    mutationFn: (id: number) => admin.excluir(id),
    onSuccess: () => {
      setExcluindo(null)
      atualizar()
    },
  })
  const criar = useMutation({
    mutationFn: () => admin.criarAdmin(novo),
    onSuccess: () => {
      setNovo(VAZIO)
      atualizar()
    },
  })

  if (usuario?.papel !== 'admin') return <Navigate to="/" replace />
  const total = contas.data?.total ?? 0
  const paginas = Math.max(1, Math.ceil(total / POR_PAGINA))
  const erros = camposComErro(criar.error)
  const mudar = (campo: keyof typeof VAZIO) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setNovo({ ...novo, [campo]: e.target.value })

  return (
    <>
      <div className="top">
        <div>
          <h1>Administração</h1>
          <p>Você vê nome, e-mail, papel e status das contas. CPF, nascimento e casas ficam de fora.</p>
        </div>
      </div>
      <ErroDaApi erro={status.error} />
      <div className="grid-side">
        <section className="box" aria-labelledby="ct-h">
          <div className="box__head">
            <div>
              <h2 id="ct-h">Contas</h2>
              <p>{total} no total</p>
            </div>
          </div>
          <div className="box__tools">
            <label className="busca">
              <span className="sr-only">Buscar conta</span>
              <input
                type="search"
                placeholder="Buscar por nome ou e-mail"
                value={busca}
                onChange={(e) => {
                  setBusca(e.target.value)
                  setPagina(0)
                }}
              />
            </label>
          </div>
          <div className="tbl">
            <table aria-busy={contas.isFetching}>
              <thead>
                <tr>
                  <th>Conta</th>
                  <th className="hide-sm">Papel</th>
                  <th>Status</th>
                  <th>
                    <span className="sr-only">Ações</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {contas.data?.contas.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <b>{c.nome}</b>
                      <small className="bloco">{c.email}</small>
                    </td>
                    <td className="hide-sm">
                      <span className={`tag ${c.papel === 'admin' ? 'tag--admin' : 'tag--muted'}`}>
                        {c.papel === 'admin' ? 'Admin' : 'Cliente'}
                      </span>
                    </td>
                    <td>
                      <span className={`tag ${c.ativo ? '' : 'tag--off'}`}>{c.ativo ? 'Ativa' : 'Bloqueada'}</span>
                    </td>
                    <td>
                      {c.id !== usuario.id && (
                        <span className="acts">
                          {c.ativo ? (
                            <button
                              className="btn btn--ghost btn--sm"
                              onClick={() => status.mutate({ id: c.id, ativo: false })}
                            >
                              Bloquear
                            </button>
                          ) : (
                            <button
                              className="btn btn--accept btn--sm"
                              onClick={() => status.mutate({ id: c.id, ativo: true })}
                            >
                              Desbloquear
                            </button>
                          )}
                          <button className="btn btn--danger-soft btn--sm" onClick={() => setExcluindo(c)}>
                            Excluir
                          </button>
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="box__foot paginas">
            <span>
              Página {pagina + 1} de {paginas}
            </span>
            <button
              className="btn btn--secondary btn--sm"
              disabled={pagina === 0}
              onClick={() => setPagina(pagina - 1)}
            >
              Anterior
            </button>
            <button
              className="btn btn--secondary btn--sm"
              disabled={pagina + 1 >= paginas}
              onClick={() => setPagina(pagina + 1)}
            >
              Próxima
            </button>
          </div>
        </section>

        <section className="box" aria-labelledby="na-h">
          <div className="box__head">
            <div>
              <h2 id="na-h">Novo administrador</h2>
              <p>Contas de admin só são criadas aqui</p>
            </div>
          </div>
          <form
            className="box__body"
            onSubmit={(e: FormEvent) => {
              e.preventDefault()
              criar.mutate()
            }}
            noValidate
          >
            <Campo rotulo="Nome completo" value={novo.nome} onChange={mudar('nome')} erro={erros.nome} />
            <Campo rotulo="CPF" inputMode="numeric" value={novo.cpf} onChange={mudar('cpf')} erro={erros.cpf} />
            <Campo
              rotulo="Nascimento"
              type="date"
              value={novo.data_nascimento}
              onChange={mudar('data_nascimento')}
              erro={erros.data_nascimento}
            />
            <Campo rotulo="E-mail" type="email" value={novo.email} onChange={mudar('email')} erro={erros.email} />
            <div>
              <Campo
                rotulo="Senha"
                type="password"
                autoComplete="new-password"
                value={novo.senha}
                onChange={mudar('senha')}
                erro={erros.senha}
              />
              <RegrasSenha senha={novo.senha} />
            </div>
            <ErroDaApi erro={Object.keys(erros).length ? null : criar.error} />
            {criar.isSuccess && <Aviso tipo="ok">Administrador criado.</Aviso>}
            <div className="btn-row">
              <button className="btn btn--primary" disabled={criar.isPending}>
                Criar administrador
              </button>
            </div>
          </form>
        </section>
      </div>

      <Confirmar
        aberto={excluindo !== null}
        titulo={`Excluir a conta de ${excluindo?.nome}?`}
        confirmar="Excluir conta"
        perigo
        ocupado={excluir.isPending}
        aoConfirmar={() => excluindo && excluir.mutate(excluindo.id)}
        aoFechar={() => {
          setExcluindo(null)
          excluir.reset()
        }}
      >
        <p>As casas de que a pessoa é dona passam para o membro mais antigo. Não dá para desfazer.</p>
        <ErroDaApi erro={excluir.error} />
      </Confirmar>
    </>
  )
}
