import { useQuery } from '@tanstack/react-query'
import { camposComErro } from '../erros'
import { useState, type FormEvent } from 'react'
import { tarifas } from '../api'
import type { ResidenciaDados } from '../api/tipos'
import { UFS } from '../dados'
import { tarifa } from '../formato'
import { ErroDaApi } from './Aviso'
import { Campo, Selecao } from './Campo'

interface Props {
  inicial?: ResidenciaDados
  salvar: string
  ocupado: boolean
  erro: unknown
  aoEnviar: (dados: ResidenciaDados) => void
  aoCancelar?: () => void
}

/** Nome, endereço, estado e distribuidora. A distribuidora define a tarifa da casa. */
export function CasaForm({ inicial, salvar, ocupado, erro, aoEnviar, aoCancelar }: Props) {
  const [dados, setDados] = useState<ResidenciaDados>(
    inicial ?? { nome: '', endereco: '', uf: 'SP', distribuidora_id: null },
  )
  const doEstado = useQuery({
    queryKey: ['tarifas', dados.uf],
    queryFn: () => tarifas.doEstado(dados.uf),
    staleTime: Infinity,
  })
  const erros = camposComErro(erro)
  const principal = doEstado.data?.distribuidoras.find((d) => d.principal)

  function enviar(e: FormEvent) {
    e.preventDefault()
    aoEnviar(dados)
  }

  return (
    <form className="form form--2" onSubmit={enviar} noValidate>
      <div className="field--full">
        <Campo
          rotulo="Nome da casa"
          maxLength={60}
          placeholder="Casa da família Silva"
          value={dados.nome}
          onChange={(e) => setDados({ ...dados, nome: e.target.value })}
          erro={erros.nome}
        />
      </div>
      <div className="field--full">
        <Campo
          rotulo="Endereço"
          maxLength={150}
          placeholder="Rua, número e bairro"
          value={dados.endereco}
          onChange={(e) => setDados({ ...dados, endereco: e.target.value })}
          erro={erros.endereco}
        />
      </div>
      <Selecao
        rotulo="Estado"
        valor={dados.uf}
        aoMudar={(uf) => setDados({ ...dados, uf, distribuidora_id: null })}
        erro={erros.uf}
      >
        {UFS.map((uf) => (
          <option key={uf}>{uf}</option>
        ))}
      </Selecao>
      <Selecao
        rotulo="Distribuidora"
        valor={dados.distribuidora_id ?? ''}
        aoMudar={(id) => setDados({ ...dados, distribuidora_id: id || null })}
        erro={erros.distribuidora_id}
        desabilitado={!doEstado.data}
        ajuda="Define a tarifa usada nos cálculos"
      >
        <option value="">{principal ? `A principal do estado (${principal.nome})` : 'A principal do estado'}</option>
        {doEstado.data?.distribuidoras.map((d) => (
          <option key={d.id} value={d.id}>
            {d.nome} · {tarifa(d.tarifa_kwh)}/kWh
          </option>
        ))}
      </Selecao>
      <div className="field--full">
        <ErroDaApi erro={erro} />
      </div>
      <div className="btn-row field--full">
        <button className="btn btn--primary" disabled={ocupado}>
          {salvar}
        </button>
        {aoCancelar && (
          <button type="button" className="btn btn--secondary" onClick={aoCancelar}>
            Cancelar
          </button>
        )}
      </div>
    </form>
  )
}
