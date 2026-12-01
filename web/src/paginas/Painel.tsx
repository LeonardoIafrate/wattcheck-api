import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { casas } from '../api'
import { BANDEIRAS, type Bandeira } from '../api/tipos'
import { Aviso, Carregando, ErroDaApi } from '../componentes/Aviso'
import { ultimaCasa } from '../locais'
import { OrdemAparelhos } from '../componentes/OrdemAparelhos'
import { ORDENS } from '../dados'
import { Selo } from '../componentes/Selo'
import { brl, iniciais, kwh, nomeDoMes, numero, tarifa, usoPorDia, watts } from '../formato'
import { idDaRota, useAtrasado } from '../hooks'

const ORIGEM = {
  informada: 'informada',
  distribuidora: 'da distribuidora escolhida',
  estado: 'da principal do estado',
  padrao: 'padrão',
}

export default function Painel() {
  const casaId = idDaRota(useParams().casaId)
  const [parametros, setParametros] = useSearchParams()
  const [busca, setBusca] = useState(parametros.get('busca') ?? '')
  const ordemId = parametros.get('ordem') ?? ORDENS[0].id
  const bandeira = (parametros.get('bandeira') as Bandeira | null) ?? undefined
  const buscaAtrasada = useAtrasado(busca.trim())
  const ordem = ORDENS.find((o) => o.id === ordemId) ?? ORDENS[0]

  useEffect(() => ultimaCasa.salvar(casaId), [casaId])

  function mudarParametro(chave: string, valor: string | undefined) {
    const novos = new URLSearchParams(parametros)
    if (valor) novos.set(chave, valor)
    else novos.delete(chave)
    setParametros(novos, { replace: true })
  }

  useEffect(() => {
    setParametros(
      (antes) => {
        const novos = new URLSearchParams(antes)
        if (buscaAtrasada) novos.set('busca', buscaAtrasada)
        else novos.delete('busca')
        return novos
      },
      { replace: true },
    )
  }, [buscaAtrasada, setParametros])

  const casa = useQuery({ queryKey: ['casa', casaId], queryFn: () => casas.buscar(casaId) })
  const consumo = useQuery({
    queryKey: ['consumo', casaId, buscaAtrasada, ordem.id, bandeira],
    queryFn: () =>
      casas.consumo(casaId, { busca: buscaAtrasada, ordem: ordem.ordem, direcao: ordem.direcao, bandeira }),
    placeholderData: keepPreviousData,
  })
  const aparelhos = useQuery({ queryKey: ['aparelhos', casaId], queryFn: () => casas.aparelhos(casaId) })
  const membros = useQuery({ queryKey: ['membros', casaId], queryFn: () => casas.membros(casaId) })
  const contas = useQuery({ queryKey: ['contas-de-luz', casaId], queryFn: () => casas.contasDeLuz(casaId) })

  if (casa.isLoading) return <Carregando />
  if (casa.error || !casa.data) return <ErroDaApi erro={casa.error ?? new Error()} />

  const c = consumo.data
  const total = c?.custo_total_reais ?? 0
  const todos = aparelhos.data ?? []
  const semHoras = todos.filter((a) => a.horas_uso_dia === null)
  const maior = c?.aparelhos.reduce((m, a) => (a.custo_reais > m.custo_reais ? a : m), c.aparelhos[0])
  const dono = membros.data?.find((m) => m.dono)
  const ultimaConta = contas.data?.[0]

  return (
    <>
      <div className="top">
        <div>
          <span className="t-label">
            Tarifa {tarifa(casa.data.tarifa_kwh)} por kWh, {ORIGEM[casa.data.tarifa_origem]}
            {casa.data.distribuidora_nome && ` (${casa.data.distribuidora_nome})`}
          </span>
          <h1>{casa.data.nome}</h1>
          <p>
            {casa.data.endereco}
            {dono && ` · dono: ${dono.nome}`}
          </p>
        </div>
        <Link className="btn btn--primary" to={`/casas/${casaId}/aparelhos/novo`}>
          Adicionar aparelho
        </Link>
      </div>

      <div className="seg" role="group" aria-label="Bandeira tarifária">
        {BANDEIRAS.map((b) => {
          const ativa = (bandeira ?? c?.bandeira) === b.id
          return (
            <button key={b.id} type="button" aria-pressed={ativa} onClick={() => mudarParametro('bandeira', b.id)}>
              <i className={`ponto ponto--${b.id}`} aria-hidden="true" />
              {b.nome}
            </button>
          )
        })}
      </div>

      <div className="kpis">
        <div className="kpi kpi--main">
          <span>Conta estimada do mês</span>
          <strong>{brl(total)}</strong>
          <small>
            30 dias, sem impostos
            {c && c.custo_bandeira_reais > 0 && `, ${brl(c.custo_bandeira_reais)} de bandeira`}
          </small>
        </div>
        <div className="kpi">
          <span>Consumo no mês</span>
          <strong>{kwh(c?.consumo_total_kwh ?? 0)}</strong>
          <small>{c ? `${c.aparelhos.length} aparelhos na conta` : '…'}</small>
        </div>
        <div className="kpi">
          <span>Aparelhos</span>
          <strong>{todos.length}</strong>
          <small>{semHoras.length ? `${semHoras.length} sem horas de uso` : 'todos com horas de uso'}</small>
        </div>
        <div className="kpi">
          <span>Maior gasto</span>
          <strong>{maior && total ? `${Math.round((maior.custo_reais / total) * 100)}%` : '—'}</strong>
          <small>{maior ? `${maior.nome}, ${brl(maior.custo_reais)}` : 'nenhum aparelho ainda'}</small>
        </div>
      </div>

      <div className="cols">
        <section className="box" aria-labelledby="ap-h">
          <div className="box__head">
            <div>
              <h2 id="ap-h">Aparelhos da casa</h2>
              <p>Quanto cada um pesa na conta do mês</p>
            </div>
          </div>
          <div className="box__tools">
            <OrdemAparelhos
              busca={busca}
              ordem={ordem.id}
              aoBuscar={setBusca}
              aoOrdenar={(id) => mudarParametro('ordem', id === ORDENS[0].id ? undefined : id)}
            />
          </div>
          <ErroDaApi erro={consumo.error} />
          {todos.length === 0 && !aparelhos.isLoading ? (
            <div className="vazio">
              <p>Nenhum aparelho cadastrado ainda.</p>
              <Link className="btn btn--primary" to={`/casas/${casaId}/aparelhos/novo`}>
                Cadastrar o primeiro
              </Link>
            </div>
          ) : c && c.aparelhos.length === 0 && buscaAtrasada ? (
            <p className="vazio">Nenhum aparelho com “{buscaAtrasada}”.</p>
          ) : (
            <div className="tbl">
              <table aria-busy={consumo.isFetching}>
                <thead>
                  <tr>
                    <th>Aparelho</th>
                    <th className="hide-sm">Uso</th>
                    <th className="num">kWh/mês</th>
                    <th className="hide-sm hide-md">Peso</th>
                    <th className="num">R$/mês</th>
                  </tr>
                </thead>
                <tbody>
                  {c?.aparelhos.map((a) => {
                    const peso = total ? (a.custo_reais / total) * 100 : 0
                    return (
                      <tr key={a.eletrodomestico_id}>
                        <td>
                          <div className="ap">
                            <Selo selo={a.eficiencia} />
                            <span>
                              <b>
                                <Link to={`/aparelhos/${a.eletrodomestico_id}`}>{a.nome}</Link>
                              </b>
                              <small>
                                {a.marca} · {watts(a.potencia_w)}
                              </small>
                            </span>
                          </div>
                        </td>
                        <td className="hide-sm">{usoPorDia(a.horas_por_dia)}</td>
                        <td className="num">{numero(a.consumo_kwh)}</td>
                        <td className="hide-sm hide-md">
                          <div className="bar" title={`${numero(peso)}% da conta`}>
                            <i style={{ width: `${Math.max(peso, 1)}%` }} />
                          </div>
                        </td>
                        <td className="num">{brl(a.custo_reais)}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
          {semHoras.length > 0 && (
            <div className="box__body">
              <Aviso tipo="atencao">
                Fora da conta por não ter horas de uso:{' '}
                {semHoras.map((a, i) => (
                  <span key={a.id}>
                    {i > 0 && ', '}
                    <Link to={`/aparelhos/${a.id}`}>{a.nome}</Link>
                  </span>
                ))}
                .
              </Aviso>
            </div>
          )}
        </section>

        <div className="stack">
          <section className="box" aria-labelledby="fa-h">
            <div className="box__head">
              <div>
                <h2 id="fa-h">Família</h2>
                <p>Quem vê e edita esta casa</p>
              </div>
              <Link className="btn btn--secondary btn--sm" to={`/casas/${casaId}/familia`}>
                Ver família
              </Link>
            </div>
            <ul className="people">
              {membros.data?.map((m) => (
                <li key={m.usuario_id}>
                  <span className="av" aria-hidden="true">
                    {iniciais(m.nome)}
                  </span>
                  {m.nome}
                  {m.dono && <span className="tag">Dono</span>}
                </li>
              ))}
            </ul>
          </section>

          <section className="box" aria-labelledby="cl-h">
            <div className="box__head">
              <div>
                <h2 id="cl-h">Conta de luz</h2>
                <p>
                  {ultimaConta
                    ? `A última registrada: ${nomeDoMes(ultimaConta.mes)}`
                    : 'Compare com a conta de verdade'}
                </p>
              </div>
              <Link className="btn btn--secondary btn--sm" to={`/casas/${casaId}/contas-de-luz`}>
                {ultimaConta ? 'Ver todas' : 'Registrar'}
              </Link>
            </div>
            {ultimaConta ? (
              <div className="calc">
                <div className="calc__row">
                  <span>Veio na conta</span>
                  <span>{kwh(ultimaConta.kwh)}</span>
                </div>
                <div className="calc__row">
                  <span>Os aparelhos somam</span>
                  <span>{kwh(ultimaConta.estimado_kwh)}</span>
                </div>
                <div
                  className={`calc__row calc__row--res${Math.abs(ultimaConta.diferenca_pct) > 15 ? ' calc__row--alerta' : ''}`}
                >
                  <span>Diferença</span>
                  <span>
                    {ultimaConta.diferenca_kwh > 0 ? '+' : ''}
                    {numero(ultimaConta.diferenca_pct)}%
                  </span>
                </div>
              </div>
            ) : (
              <p className="box__texto">
                Registre o kWh que veio na conta do mês para ver se falta algum aparelho na lista.
              </p>
            )}
          </section>
        </div>
      </div>
    </>
  )
}
