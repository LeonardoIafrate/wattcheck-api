import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { casas, convites } from '../api'
import type { Membro } from '../api/tipos'
import { Aviso, Carregando, ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { Confirmar } from '../componentes/Confirmar'
import { data, iniciais } from '../formato'
import { idDaRota } from '../hooks'
import { useSessao } from '../sessao-contexto'

type Acao = { tipo: 'remover' | 'dono'; membro: Membro } | { tipo: 'sair' } | null

const STATUS = { pendente: 'Esperando resposta', aceito: 'Aceito', recusado: 'Recusado', cancelado: 'Cancelado' }

export default function Familia() {
  const casaId = idDaRota(useParams().casaId)
  const { usuario } = useSessao()
  const cliente = useQueryClient()
  const navegar = useNavigate()
  const [acao, setAcao] = useState<Acao>(null)
  const [email, setEmail] = useState('')

  const casa = useQuery({ queryKey: ['casa', casaId], queryFn: () => casas.buscar(casaId) })
  const membros = useQuery({ queryKey: ['membros', casaId], queryFn: () => casas.membros(casaId) })
  const sou_dono = casa.data?.sou_dono ?? false
  const enviados = useQuery({
    queryKey: ['convites', 'enviados', casaId],
    queryFn: () => casas.convites(casaId),
    enabled: sou_dono,
  })

  const atualizar = () => {
    cliente.invalidateQueries({ queryKey: ['membros', casaId] })
    cliente.invalidateQueries({ queryKey: ['convites', 'enviados', casaId] })
    cliente.invalidateQueries({ queryKey: ['casa', casaId] })
    cliente.invalidateQueries({ queryKey: ['casas'] })
  }

  const convidar = useMutation({
    mutationFn: () => casas.convidar(casaId, email),
    onSuccess: () => {
      setEmail('')
      atualizar()
    },
  })
  const cancelar = useMutation({ mutationFn: convites.cancelar, onSuccess: atualizar })
  const executar = useMutation({
    mutationFn: async () => {
      if (!acao) return
      if (acao.tipo === 'sair') return casas.removerMembro(casaId, usuario!.id)
      if (acao.tipo === 'remover') return casas.removerMembro(casaId, acao.membro.usuario_id)
      return casas.passarDono(casaId, acao.membro.usuario_id)
    },
    onSuccess: () => {
      const saiu = acao?.tipo === 'sair'
      setAcao(null)
      atualizar()
      if (saiu) navegar('/casas')
    },
  })

  if (casa.isLoading || membros.isLoading) return <Carregando />

  function enviarConvite(e: FormEvent) {
    e.preventDefault()
    convidar.mutate()
  }

  const pendentes = enviados.data?.filter((c) => c.status === 'pendente') ?? []
  const historico = enviados.data?.filter((c) => c.status !== 'pendente') ?? []

  return (
    <>
      <div className="top">
        <div>
          <span className="t-label">{casa.data?.nome}</span>
          <h1>Família</h1>
          <p>Quem é da família vê e edita os aparelhos da casa. Cada um vê só o nome dos outros.</p>
        </div>
        {!sou_dono && (
          <button className="btn btn--danger-soft" onClick={() => setAcao({ tipo: 'sair' })}>
            Sair da família
          </button>
        )}
      </div>

      <div className="grid-side">
        <section className="box" aria-labelledby="mb-h">
          <div className="box__head">
            <div>
              <h2 id="mb-h">Membros</h2>
              <p>{membros.data?.length} pessoas</p>
            </div>
          </div>
          <ul className="list">
            {membros.data?.map((m) => (
              <li key={m.usuario_id}>
                <span className="av" aria-hidden="true">
                  {iniciais(m.nome)}
                </span>
                <span className="grow">
                  {m.nome}
                  {m.usuario_id === usuario?.id && <small>você</small>}
                </span>
                {m.dono && <span className="tag">Dono</span>}
                {sou_dono && !m.dono && (
                  <span className="acts">
                    <button className="btn btn--ghost btn--sm" onClick={() => setAcao({ tipo: 'dono', membro: m })}>
                      Passar a casa
                    </button>
                    <button
                      className="btn btn--danger-soft btn--sm"
                      onClick={() => setAcao({ tipo: 'remover', membro: m })}
                    >
                      Remover
                    </button>
                  </span>
                )}
              </li>
            ))}
          </ul>
        </section>

        {sou_dono && (
          <div className="stack">
            <section className="box" aria-labelledby="cv-h">
              <div className="box__head">
                <div>
                  <h2 id="cv-h">Convidar alguém</h2>
                  <p>A pessoa já precisa ter conta no WattCheck</p>
                </div>
              </div>
              <form className="box__body" onSubmit={enviarConvite} noValidate>
                <Campo
                  rotulo="E-mail da pessoa"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  erro={camposComErro(convidar.error).email}
                />
                <ErroDaApi erro={Object.keys(camposComErro(convidar.error)).length ? null : convidar.error} />
                {convidar.isSuccess && <Aviso tipo="ok">Convite enviado. Ele aparece para a pessoa em Convites.</Aviso>}
                <div className="btn-row">
                  <button className="btn btn--primary" disabled={convidar.isPending || !email}>
                    Enviar convite
                  </button>
                </div>
              </form>
            </section>

            <section className="box" aria-labelledby="pd-h">
              <div className="box__head">
                <div>
                  <h2 id="pd-h">Convites enviados</h2>
                  <p>{pendentes.length ? `${pendentes.length} esperando resposta` : 'Nenhum esperando resposta'}</p>
                </div>
              </div>
              <ul className="list">
                {[...pendentes, ...historico].map((c) => (
                  <li key={c.id}>
                    <span className="grow">
                      {c.convidado_nome}
                      <small>enviado em {data(c.criado_em)}</small>
                    </span>
                    <span
                      className={`tag ${c.status === 'pendente' ? 'tag--wait' : c.status === 'aceito' ? '' : 'tag--muted'}`}
                    >
                      {STATUS[c.status]}
                    </span>
                    {c.status === 'pendente' && (
                      <button
                        className="btn btn--danger-soft btn--sm"
                        onClick={() => cancelar.mutate(c.id)}
                        disabled={cancelar.isPending}
                      >
                        Cancelar
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          </div>
        )}
      </div>

      <Confirmar
        aberto={acao !== null}
        titulo={
          acao?.tipo === 'sair'
            ? 'Sair da família?'
            : acao?.tipo === 'remover'
              ? `Remover ${acao.membro.nome}?`
              : `Passar a casa para ${acao?.membro.nome}?`
        }
        confirmar={acao?.tipo === 'dono' ? 'Passar a casa' : acao?.tipo === 'sair' ? 'Sair' : 'Remover'}
        perigo={acao?.tipo !== 'dono'}
        ocupado={executar.isPending}
        aoConfirmar={() => executar.mutate()}
        aoFechar={() => {
          setAcao(null)
          executar.reset()
        }}
      >
        <p>
          {acao?.tipo === 'sair' && 'Você deixa de ver esta casa. Para voltar, o dono precisa convidar você de novo.'}
          {acao?.tipo === 'remover' && 'A pessoa deixa de ver esta casa. Para voltar, ela precisa de um convite novo.'}
          {acao?.tipo === 'dono' &&
            'A pessoa vira a dona e você continua na família, como membro. Só ela poderá alterar a casa e convidar.'}
        </p>
        <ErroDaApi erro={executar.error} />
      </Confirmar>
    </>
  )
}
