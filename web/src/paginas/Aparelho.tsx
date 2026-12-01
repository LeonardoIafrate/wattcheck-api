import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { aparelhos } from '../api'
import type { AparelhoDados } from '../api/tipos'
import { Aviso, Carregando, ErroDaApi } from '../componentes/Aviso'
import { AparelhoForm } from '../componentes/AparelhoForm'
import { Confirmar } from '../componentes/Confirmar'
import { Selo } from '../componentes/Selo'
import { brl, numero, tarifa, usoPorDia, watts } from '../formato'
import { idDaRota } from '../hooks'

export default function Aparelho() {
  const id = idDaRota(useParams().aparelhoId)
  const navegar = useNavigate()
  const cliente = useQueryClient()
  const [excluindo, setExcluindo] = useState(false)
  const [salvo, setSalvo] = useState(false)

  const aparelho = useQuery({ queryKey: ['aparelho', id], queryFn: () => aparelhos.buscar(id) })
  const temHoras = aparelho.data?.horas_uso_dia != null
  const consumo = useQuery({
    queryKey: ['aparelho', id, 'consumo'],
    queryFn: () => aparelhos.consumo(id, { dias: 30 }),
    enabled: temHoras,
  })

  const casaId = aparelho.data?.residencia_id
  const atualizarCasa = () => {
    cliente.invalidateQueries({ queryKey: ['consumo', casaId] })
    cliente.invalidateQueries({ queryKey: ['aparelhos', casaId] })
    cliente.invalidateQueries({ queryKey: ['contas-de-luz', casaId] })
  }

  const alterar = useMutation({
    mutationFn: (dados: AparelhoDados) => aparelhos.alterar(id, dados),
    onSuccess: (novo) => {
      cliente.setQueryData(['aparelho', id], novo)
      cliente.invalidateQueries({ queryKey: ['aparelho', id, 'consumo'] })
      atualizarCasa()
      setSalvo(true)
    },
  })
  const excluir = useMutation({
    mutationFn: () => aparelhos.excluir(id),
    onSuccess: () => {
      atualizarCasa()
      navegar(`/casas/${casaId}`)
    },
  })

  if (aparelho.isLoading) return <Carregando />
  if (!aparelho.data) return <ErroDaApi erro={aparelho.error} />
  const a = aparelho.data
  const c = consumo.data

  return (
    <>
      <div className="top">
        <div>
          <span className="crumb">
            <Link to={`/casas/${a.residencia_id}`}>Painel</Link> / {a.nome}
          </span>
          <h1>{a.nome}</h1>
          <p>
            {a.marca} {a.modelo} · {watts(a.potencia_w)} · {usoPorDia(a.horas_uso_dia)}
          </p>
        </div>
        <Selo selo={a.eficiencia} />
      </div>

      <div className="grid-side">
        <section className="box" aria-labelledby="ed-h">
          <div className="box__head">
            <div>
              <h2 id="ed-h">Editar</h2>
              <p>Qualquer pessoa da família pode alterar</p>
            </div>
          </div>
          <div className="box__body">
            {salvo && !alterar.isPending && <Aviso tipo="ok">Alterações salvas.</Aviso>}
            <AparelhoForm
              key={JSON.stringify(a)}
              inicial={a}
              salvar="Salvar alterações"
              ocupado={alterar.isPending}
              erro={alterar.error}
              aoEnviar={(dados) => {
                setSalvo(false)
                alterar.mutate(dados)
              }}
              extra={
                <button type="button" className="btn btn--danger-soft" onClick={() => setExcluindo(true)}>
                  Excluir aparelho
                </button>
              }
            />
          </div>
        </section>

        <aside className="box" aria-labelledby="co-h">
          <div className="box__head">
            <div>
              <h2 id="co-h">Quanto custa</h2>
              <p>Em 30 dias, sem impostos</p>
            </div>
          </div>
          {c ? (
            <div className="calc">
              <div className="calc__row">
                <span>
                  {watts(c.potencia_w)} × {numero(c.horas_por_dia, 2)} h × {c.dias} dias
                </span>
                <span>{numero(c.consumo_kwh)} kWh</span>
              </div>
              <div className="calc__row">
                <span>
                  {numero(c.consumo_kwh)} kWh × {tarifa(c.tarifa_kwh + c.adicional_bandeira_kwh)}
                </span>
                <span>{brl(c.custo_reais)}</span>
              </div>
              <div className="calc__row calc__row--res">
                <span>Por mês</span>
                <span>{brl(c.custo_reais)}</span>
              </div>
            </div>
          ) : (
            <p className="box__texto">Informe as horas de uso por dia para ver o custo.</p>
          )}
        </aside>
      </div>

      <Confirmar
        aberto={excluindo}
        titulo={`Excluir ${a.nome}?`}
        confirmar="Excluir"
        perigo
        ocupado={excluir.isPending}
        aoConfirmar={() => excluir.mutate()}
        aoFechar={() => setExcluindo(false)}
      >
        <p>Ele sai da lista e da conta da casa. Não dá para desfazer.</p>
        <ErroDaApi erro={excluir.error} />
      </Confirmar>
    </>
  )
}
