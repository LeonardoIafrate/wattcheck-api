import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { EFICIENCIAS, type AparelhoDados, type Eficiencia } from '../api/tipos'
import { ErroDaApi } from './Aviso'
import { Campo, Selecao } from './Campo'

interface Props {
  inicial?: AparelhoDados
  salvar: string
  ocupado: boolean
  erro: unknown
  aoEnviar: (dados: AparelhoDados) => void
  extra?: React.ReactNode
}

/** Horas e minutos por dia viram horas decimais (0,5 = 30 minutos), como a API espera. */
function separar(horas: number | null) {
  if (horas === null) return { h: '', min: '' }
  const total = Math.round(horas * 60)
  return { h: String(Math.floor(total / 60)), min: String(total % 60) }
}

export function AparelhoForm({ inicial, salvar, ocupado, erro, aoEnviar, extra }: Props) {
  const [dados, setDados] = useState({
    nome: inicial?.nome ?? '',
    marca: inicial?.marca ?? '',
    modelo: inicial?.modelo ?? '',
    eficiencia: inicial?.eficiencia ?? ('A' as Eficiencia),
    potencia: inicial ? String(inicial.potencia_w) : '',
    ...separar(inicial?.horas_uso_dia ?? null),
  })
  const [semUso, setSemUso] = useState(inicial ? inicial.horas_uso_dia === null : false)
  const erros = camposComErro(erro)
  const mudar = (campo: keyof typeof dados) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setDados({ ...dados, [campo]: e.target.value })

  function enviar(e: FormEvent) {
    e.preventDefault()
    const horas = semUso ? null : (Number(dados.h) || 0) + (Number(dados.min) || 0) / 60
    aoEnviar({
      nome: dados.nome,
      marca: dados.marca,
      modelo: dados.modelo,
      eficiencia: dados.eficiencia,
      potencia_w: Number(dados.potencia.replace(',', '.')),
      horas_uso_dia: horas === null ? null : Math.round(horas * 10000) / 10000,
    })
  }

  return (
    <form className="form form--2" onSubmit={enviar} noValidate>
      <div className="field--full">
        <Campo
          rotulo="Nome"
          placeholder="Chuveiro elétrico"
          maxLength={60}
          value={dados.nome}
          onChange={mudar('nome')}
          erro={erros.nome}
        />
      </div>
      <Campo
        rotulo="Marca"
        placeholder="Lorenzetti"
        maxLength={60}
        value={dados.marca}
        onChange={mudar('marca')}
        erro={erros.marca}
      />
      <Campo
        rotulo="Modelo"
        placeholder="Acqua Ultra"
        maxLength={60}
        value={dados.modelo}
        onChange={mudar('modelo')}
        erro={erros.modelo}
        ajuda="Não pode repetir na mesma casa"
      />
      <Selecao
        rotulo="Selo Procel / Inmetro"
        valor={dados.eficiencia}
        aoMudar={(v) => setDados({ ...dados, eficiencia: v as Eficiencia })}
        erro={erros.eficiencia}
      >
        {EFICIENCIAS.map((e) => (
          <option key={e}>{e}</option>
        ))}
      </Selecao>
      <Campo
        rotulo="Potência"
        inputMode="decimal"
        unidade="W"
        placeholder="6800"
        value={dados.potencia}
        onChange={mudar('potencia')}
        erro={erros.potencia_w}
        ajuda="Está na etiqueta ou no manual"
      />
      <fieldset className="field field--full" disabled={semUso}>
        <legend>Uso por dia</legend>
        <div className="pair">
          <Campo rotulo="Horas" type="number" min={0} max={24} unidade="h" value={dados.h} onChange={mudar('h')} />
          <Campo
            rotulo="Minutos"
            type="number"
            min={0}
            max={59}
            unidade="min"
            value={dados.min}
            onChange={mudar('min')}
          />
        </div>
        {erros.horas_uso_dia && <small className="field__erro">{erros.horas_uso_dia}</small>}
      </fieldset>
      <label className="check field--full">
        <input type="checkbox" checked={semUso} onChange={(e) => setSemUso(e.target.checked)} />
        Ainda não sei quanto tempo fica ligado (o aparelho fica fora da conta até informar)
      </label>
      <div className="field--full">
        <ErroDaApi erro={erro} />
      </div>
      <div className="btn-row field--full">
        <button className="btn btn--primary" disabled={ocupado}>
          {salvar}
        </button>
        {extra}
      </div>
    </form>
  )
}
