import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { casas } from '../api'
import { Carregando, ErroDaApi } from '../componentes/Aviso'
import { CasaForm } from '../componentes/CasaForm'
import { tarifa } from '../formato'

export default function Casas() {
  const lista = useQuery({ queryKey: ['casas'], queryFn: casas.listar })
  const cliente = useQueryClient()
  const navegar = useNavigate()
  const [criando, setCriando] = useState(false)

  const criar = useMutation({
    mutationFn: casas.criar,
    onSuccess: (casa) => {
      cliente.invalidateQueries({ queryKey: ['casas'] })
      navegar(`/casas/${casa.id}`)
    },
  })

  if (lista.isLoading) return <Carregando />
  const semCasas = lista.data?.length === 0

  return (
    <>
      <div className="top">
        <div>
          <h1>Minhas casas</h1>
          <p>As casas de que você é dono e as das famílias em que você entrou.</p>
        </div>
        {!criando && !semCasas && (
          <button className="btn btn--primary" onClick={() => setCriando(true)}>
            Adicionar casa
          </button>
        )}
      </div>
      <ErroDaApi erro={lista.error} />

      {(criando || semCasas) && (
        <section className="box" aria-labelledby="nova-h">
          <div className="box__head">
            <div>
              <h2 id="nova-h">{semCasas ? 'Cadastre a sua primeira casa' : 'Nova casa'}</h2>
              <p>Depois você adiciona os aparelhos e convida quem mora com você.</p>
            </div>
          </div>
          <div className="box__body">
            <CasaForm
              salvar="Criar casa"
              ocupado={criar.isPending}
              erro={criar.error}
              aoEnviar={(dados) => criar.mutate(dados)}
              aoCancelar={semCasas ? undefined : () => setCriando(false)}
            />
          </div>
        </section>
      )}

      {!semCasas && (
        <div className="houses-grid">
          {lista.data?.map((casa) => (
            <Link key={casa.id} className="house" to={`/casas/${casa.id}`}>
              <div className="house__top">
                <span className="house__ic" aria-hidden="true">
                  {casa.nome[0].toUpperCase()}
                </span>
                <div>
                  <h3>{casa.nome}</h3>
                  <p>{casa.endereco}</p>
                </div>
              </div>
              <div className="house__nums">
                <span>
                  <b>{tarifa(casa.tarifa_kwh)}</b>por kWh
                </span>
                <span>
                  <b>{casa.uf ?? '—'}</b>
                  {casa.distribuidora_nome ?? 'tarifa padrão'}
                </span>
              </div>
              <span className={`tag ${casa.sou_dono ? '' : 'tag--muted'}`}>
                {casa.sou_dono ? 'Você é o dono' : 'Membro'}
              </span>
            </Link>
          ))}
        </div>
      )}
    </>
  )
}
