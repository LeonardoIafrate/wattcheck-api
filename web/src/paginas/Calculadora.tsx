import { useMutation } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { calculos } from '../api'
import { ErroDaApi } from '../componentes/Aviso'
import { Campo } from '../componentes/Campo'
import { numero } from '../formato'

const paraNumero = (texto: string) => Number(texto.replace(',', '.'))

export default function Calculadora() {
  const [consumo, setConsumo] = useState('')
  const [horas, setHoras] = useState('')
  const calcular = useMutation({ mutationFn: () => calculos.potencia(paraNumero(consumo), paraNumero(horas)) })
  const erros = camposComErro(calcular.error)

  function enviar(e: FormEvent) {
    e.preventDefault()
    calcular.mutate()
  }

  return (
    <>
      <div className="top">
        <div>
          <h1>Calculadora de potência</h1>
          <p>Para quando a etiqueta mostra o consumo em kWh por mês, mas não a potência em watts.</p>
        </div>
      </div>
      <div className="grid-2">
        <section className="box">
          <form className="box__body" onSubmit={enviar} noValidate>
            <Campo
              rotulo="Consumo da etiqueta"
              inputMode="decimal"
              unidade="kWh/mês"
              value={consumo}
              onChange={(e) => setConsumo(e.target.value)}
              erro={erros.consumo_kwh_mes}
            />
            <Campo
              rotulo="Horas ligado por dia"
              inputMode="decimal"
              unidade="h"
              value={horas}
              onChange={(e) => setHoras(e.target.value)}
              erro={erros.horas_por_dia}
              ajuda="Geladeira e freezer: 24 horas"
            />
            <ErroDaApi erro={Object.keys(erros).length ? null : calcular.error} />
            <div className="btn-row">
              <button className="btn btn--primary" disabled={calcular.isPending || !consumo || !horas}>
                Calcular
              </button>
            </div>
          </form>
        </section>
        <section className="result" aria-live="polite">
          <span>Potência estimada</span>
          <p className="big">{calcular.data ? `${numero(calcular.data.potencia_w, 0)} W` : '— W'}</p>
          <small>
            {calcular.data
              ? `${numero(calcular.data.consumo_kwh_mes)} kWh ÷ (${calcular.data.dias} dias × ${numero(calcular.data.horas_por_dia)} h) × 1000`
              : 'consumo mensal ÷ (30 dias × horas por dia) × 1000'}
          </small>
        </section>
      </div>
    </>
  )
}
