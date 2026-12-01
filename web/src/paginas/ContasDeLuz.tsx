import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { useParams } from 'react-router-dom'
import { casas } from '../api'
import type { ContaLuz } from '../api/tipos'
import { Aviso, Carregando, ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { Confirmar } from '../componentes/Confirmar'
import { brl, mesAtual, nomeDoMes, numero, tarifa } from '../formato'
import { idDaRota } from '../hooks'

const numeroOuNulo = (texto: string) => (texto.trim() ? Number(texto.replace(',', '.')) : null)

function mesAnterior(): string {
  const hoje = new Date()
  return mesAtual(new Date(hoje.getFullYear(), hoje.getMonth() - 1, 1))
}

export default function ContasDeLuz() {
  const casaId = idDaRota(useParams().casaId)
  const cliente = useQueryClient()
  const [form, setForm] = useState({ mes: mesAnterior(), kwh: '', valor: '' })
  const [editando, setEditando] = useState<string | null>(null)
  const [excluindo, setExcluindo] = useState<ContaLuz | null>(null)

  const casa = useQuery({ queryKey: ['casa', casaId], queryFn: () => casas.buscar(casaId) })
  const contas = useQuery({ queryKey: ['contas-de-luz', casaId], queryFn: () => casas.contasDeLuz(casaId) })
  const atualizar = () => cliente.invalidateQueries({ queryKey: ['contas-de-luz', casaId] })

  const salvar = useMutation({
    mutationFn: () => {
      const dados = { kwh: numeroOuNulo(form.kwh) ?? 0, valor_reais: numeroOuNulo(form.valor) }
      return editando
        ? casas.alterarContaDeLuz(casaId, editando, dados)
        : casas.registrarContaDeLuz(casaId, { mes: form.mes, ...dados })
    },
    onSuccess: () => {
      atualizar()
      setEditando(null)
      setForm({ mes: mesAnterior(), kwh: '', valor: '' })
    },
  })
  const excluir = useMutation({
    mutationFn: (mes: string) => casas.excluirContaDeLuz(casaId, mes),
    onSuccess: () => {
      atualizar()
      setExcluindo(null)
    },
  })
  const erros = camposComErro(salvar.error)

  function editar(conta: ContaLuz) {
    salvar.reset()
    setEditando(conta.mes)
    window.scrollTo({ top: 0, behavior: 'smooth' })
    setForm({
      mes: conta.mes,
      kwh: String(conta.kwh).replace('.', ','),
      valor: conta.valor_reais === null ? '' : String(conta.valor_reais).replace('.', ','),
    })
  }

  function enviar(e: FormEvent) {
    e.preventDefault()
    salvar.mutate()
  }

  const maiorKwh = Math.max(1, ...(contas.data ?? []).flatMap((c) => [c.kwh, c.estimado_kwh]))

  return (
    <>
      <div className="top">
        <div>
          <span className="t-label">{casa.data?.nome}</span>
          <h1>Contas de luz</h1>
          <p>O kWh que veio na conta comparado com o que os aparelhos cadastrados somam.</p>
        </div>
      </div>

      <div className="stack">
        <section className="box" aria-labelledby="nova-h">
          <div className="box__head">
            <div>
              <h2 id="nova-h">{editando ? `Corrigir ${nomeDoMes(editando)}` : 'Registrar uma conta'}</h2>
              <p>Os números estão na conta da distribuidora</p>
            </div>
          </div>
          <form className="box__body" onSubmit={enviar} noValidate>
            <div className="form-linha">
              <Campo
                rotulo="Mês"
                type="month"
                max={mesAtual()}
                value={form.mes}
                disabled={editando !== null}
                onChange={(e) => setForm({ ...form, mes: e.target.value })}
                erro={erros.mes}
              />
              <Campo
                rotulo="Consumo"
                inputMode="decimal"
                unidade="kWh"
                value={form.kwh}
                onChange={(e) => setForm({ ...form, kwh: e.target.value })}
                erro={erros.kwh}
              />
              <Campo
                rotulo="Valor total (opcional)"
                inputMode="decimal"
                unidade="R$"
                value={form.valor}
                onChange={(e) => setForm({ ...form, valor: e.target.value })}
                erro={erros.valor_reais}
                ajuda="Com impostos e bandeira, como veio na conta"
              />
              <div className="btn-row">
                <button className="btn btn--primary" disabled={salvar.isPending}>
                  {editando ? 'Salvar correção' : 'Registrar'}
                </button>
                {editando && (
                  <button
                    type="button"
                    className="btn btn--secondary"
                    onClick={() => {
                      setEditando(null)
                      setForm({ mes: mesAnterior(), kwh: '', valor: '' })
                    }}
                  >
                    Cancelar
                  </button>
                )}
              </div>
            </div>
            <ErroDaApi erro={Object.keys(erros).length ? null : salvar.error} />
            {salvar.isSuccess && <Aviso tipo="ok">Conta salva.</Aviso>}
          </form>
        </section>
        <section className="box" aria-labelledby="hist-h">
          <div className="box__head">
            <div>
              <h2 id="hist-h">Mês a mês</h2>
              <p>A estimativa usa os aparelhos de hoje e os dias de cada mês</p>
            </div>
          </div>
          {contas.isLoading ? (
            <Carregando />
          ) : contas.data?.length === 0 ? (
            <p className="vazio">Nenhuma conta registrada ainda. Comece pela do mês passado.</p>
          ) : (
            <div className="tbl">
              <table>
                <thead>
                  <tr>
                    <th>Mês</th>
                    <th className="hide-sm">Conta × aparelhos</th>
                    <th className="num">Conta</th>
                    <th className="num">Aparelhos</th>
                    <th className="num">Diferença</th>
                    <th className="num hide-sm">R$/kWh pago</th>
                    <th>
                      <span className="sr-only">Ações</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {contas.data?.map((c) => (
                    <tr key={c.mes}>
                      <td>
                        <b className="capitalizar">{nomeDoMes(c.mes)}</b>
                        {c.valor_reais !== null && <small className="bloco">{brl(c.valor_reais)}</small>}
                      </td>
                      <td className="hide-sm">
                        <div className="comparar" aria-hidden="true">
                          <i style={{ width: `${(c.kwh / maiorKwh) * 100}%` }} />
                          <i className="estimado" style={{ width: `${(c.estimado_kwh / maiorKwh) * 100}%` }} />
                        </div>
                      </td>
                      <td className="num">{numero(c.kwh)} kWh</td>
                      <td className="num">{numero(c.estimado_kwh)} kWh</td>
                      <td className="num">
                        <span className={Math.abs(c.diferenca_pct) > 15 ? 'alerta' : undefined}>
                          {c.diferenca_kwh > 0 ? '+' : ''}
                          {numero(c.diferenca_pct)}%
                        </span>
                      </td>
                      <td className="num hide-sm">{c.tarifa_paga_kwh === null ? '—' : tarifa(c.tarifa_paga_kwh)}</td>
                      <td>
                        <span className="acts">
                          <button className="btn btn--ghost btn--sm" onClick={() => editar(c)}>
                            Corrigir
                          </button>
                          <button className="btn btn--danger-soft btn--sm" onClick={() => setExcluindo(c)}>
                            Excluir
                          </button>
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {contas.data && contas.data.length > 0 && (
            <div className="box__body">
              <p className="legenda">
                <i className="leg leg--conta" /> conta de luz <i className="leg leg--estimado" /> soma dos aparelhos.
                Diferença acima de 15% costuma ser aparelho faltando ou horas de uso abaixo do real.
              </p>
            </div>
          )}
        </section>
      </div>

      <Confirmar
        aberto={excluindo !== null}
        titulo={`Excluir a conta de ${excluindo ? nomeDoMes(excluindo.mes) : ''}?`}
        confirmar="Excluir"
        perigo
        ocupado={excluir.isPending}
        aoConfirmar={() => excluindo && excluir.mutate(excluindo.mes)}
        aoFechar={() => setExcluindo(null)}
      >
        <p>O registro do mês sai da comparação. Não dá para desfazer.</p>
      </Confirmar>
    </>
  )
}
