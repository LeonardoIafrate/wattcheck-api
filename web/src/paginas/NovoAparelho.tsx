import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { casas } from '../api'
import type { AparelhoDados } from '../api/tipos'
import { AparelhoForm } from '../componentes/AparelhoForm'
import { idDaRota } from '../hooks'

export default function NovoAparelho() {
  const casaId = idDaRota(useParams().casaId)
  const navegar = useNavigate()
  const cliente = useQueryClient()
  const criar = useMutation({
    mutationFn: (dados: AparelhoDados) => casas.cadastrarAparelho(casaId, dados),
    onSuccess: () => {
      cliente.invalidateQueries({ queryKey: ['consumo', casaId] })
      cliente.invalidateQueries({ queryKey: ['aparelhos', casaId] })
      cliente.invalidateQueries({ queryKey: ['contas-de-luz', casaId] })
      navegar(`/casas/${casaId}`)
    },
  })

  return (
    <>
      <div className="top">
        <div>
          <span className="crumb">
            <Link to={`/casas/${casaId}`}>Painel</Link> / Novo aparelho
          </span>
          <h1>Adicionar aparelho</h1>
          <p>A potência e as horas de uso definem quanto ele pesa na conta.</p>
        </div>
      </div>
      <div className="grid-side">
        <section className="box">
          <div className="box__body">
            <AparelhoForm
              salvar="Cadastrar aparelho"
              ocupado={criar.isPending}
              erro={criar.error}
              aoEnviar={(dados) => criar.mutate(dados)}
              extra={
                <Link className="btn btn--secondary" to={`/casas/${casaId}`}>
                  Cancelar
                </Link>
              }
            />
          </div>
        </section>
        <aside className="box">
          <div className="box__head">
            <div>
              <h2>Não sabe a potência?</h2>
              <p>Use o consumo da etiqueta</p>
            </div>
          </div>
          <div className="box__body">
            <p className="box__texto">
              A etiqueta do Inmetro mostra o consumo em kWh por mês. A calculadora transforma esse número na potência em
              watts.
            </p>
            <Link className="btn btn--secondary" to="/calculadora">
              Abrir a calculadora
            </Link>
          </div>
        </aside>
      </div>
    </>
  )
}
