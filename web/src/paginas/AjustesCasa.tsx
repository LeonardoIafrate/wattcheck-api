import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { casas } from '../api'
import { Aviso, Carregando, ErroDaApi } from '../componentes/Aviso'
import { CasaForm } from '../componentes/CasaForm'
import { Confirmar } from '../componentes/Confirmar'
import { idDaRota } from '../hooks'

export default function AjustesCasa() {
  const casaId = idDaRota(useParams().casaId)
  const cliente = useQueryClient()
  const navegar = useNavigate()
  const [excluindo, setExcluindo] = useState(false)
  const casa = useQuery({ queryKey: ['casa', casaId], queryFn: () => casas.buscar(casaId) })

  const salvar = useMutation({
    mutationFn: (dados: Parameters<typeof casas.alterar>[1]) => casas.alterar(casaId, dados),
    onSuccess: (nova) => {
      cliente.setQueryData(['casa', casaId], nova)
      cliente.invalidateQueries({ queryKey: ['casas'] })
      cliente.invalidateQueries({ queryKey: ['consumo', casaId] })
    },
  })
  const excluir = useMutation({
    mutationFn: () => casas.excluir(casaId),
    onSuccess: () => {
      cliente.invalidateQueries({ queryKey: ['casas'] })
      navegar('/casas')
    },
  })

  if (casa.isLoading) return <Carregando />
  if (!casa.data) return <ErroDaApi erro={casa.error} />
  if (!casa.data.sou_dono) return <Navigate to={`/casas/${casaId}`} replace />
  const c = casa.data

  return (
    <>
      <div className="top">
        <div>
          <span className="t-label">{c.nome}</span>
          <h1>Ajustes da casa</h1>
          <p>Só o dono altera os dados da casa.</p>
        </div>
      </div>
      <div className="grid-side">
        <section className="box" aria-labelledby="dc-h">
          <div className="box__head">
            <div>
              <h2 id="dc-h">Dados da casa</h2>
              <p>Mudar o estado ou a distribuidora muda a tarifa de todos os cálculos</p>
            </div>
          </div>
          <div className="box__body">
            {salvar.isSuccess && <Aviso tipo="ok">Casa atualizada.</Aviso>}
            <CasaForm
              key={JSON.stringify(c)}
              inicial={{ nome: c.nome, endereco: c.endereco, uf: c.uf ?? 'SP', distribuidora_id: c.distribuidora_id }}
              salvar="Salvar alterações"
              ocupado={salvar.isPending}
              erro={salvar.error}
              aoEnviar={(dados) => salvar.mutate(dados)}
            />
          </div>
        </section>
        <section className="box danger" aria-labelledby="ex-h">
          <div className="box__head">
            <div>
              <h2 id="ex-h">Excluir a casa</h2>
              <p>Apaga os aparelhos, as contas de luz e a família desta casa</p>
            </div>
          </div>
          <div className="box__body">
            <p className="box__texto">Se quiser só sair, passe a casa para outro membro na tela Família.</p>
            <div className="btn-row">
              <button className="btn btn--danger-soft" onClick={() => setExcluindo(true)}>
                Excluir casa
              </button>
            </div>
          </div>
        </section>
      </div>
      <Confirmar
        aberto={excluindo}
        titulo={`Excluir ${c.nome}?`}
        confirmar="Excluir casa"
        perigo
        ocupado={excluir.isPending}
        aoConfirmar={() => excluir.mutate()}
        aoFechar={() => setExcluindo(false)}
      >
        <p>Todos os aparelhos, contas de luz e convites desta casa são apagados, e a família perde o acesso.</p>
        <ErroDaApi erro={excluir.error} />
      </Confirmar>
    </>
  )
}
