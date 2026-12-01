import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { convites } from '../api'
import { Carregando, ErroDaApi } from '../componentes/Aviso'
import { data } from '../formato'

const STATUS = { pendente: 'Pendente', aceito: 'Aceito', recusado: 'Recusado', cancelado: 'Cancelado pelo dono' }

export default function Convites() {
  const [todos, setTodos] = useState(false)
  const cliente = useQueryClient()
  const lista = useQuery({ queryKey: ['convites', 'recebidos', !todos], queryFn: () => convites.recebidos(!todos) })

  const atualizar = () => {
    cliente.invalidateQueries({ queryKey: ['convites', 'recebidos'] })
    cliente.invalidateQueries({ queryKey: ['casas'] })
  }
  const aceitar = useMutation({ mutationFn: convites.aceitar, onSuccess: atualizar })
  const recusar = useMutation({ mutationFn: convites.recusar, onSuccess: atualizar })

  return (
    <>
      <div className="top">
        <div>
          <h1>Convites</h1>
          <p>Ao aceitar, você entra na família e passa a ver os aparelhos da casa.</p>
        </div>
        <div className="seg" role="group" aria-label="Quais convites mostrar">
          <button type="button" aria-pressed={!todos} onClick={() => setTodos(false)}>
            Pendentes
          </button>
          <button type="button" aria-pressed={todos} onClick={() => setTodos(true)}>
            Todos
          </button>
        </div>
      </div>
      <ErroDaApi erro={aceitar.error ?? recusar.error} />
      <section className="box">
        {lista.isLoading ? (
          <Carregando />
        ) : lista.data?.length === 0 ? (
          <p className="vazio">{todos ? 'Você ainda não recebeu convites.' : 'Nenhum convite esperando resposta.'}</p>
        ) : (
          <ul className="list">
            {lista.data?.map((c) => (
              <li key={c.id}>
                <span className="grow">
                  <b>{c.residencia_nome}</b>
                  <small>recebido em {data(c.criado_em)}</small>
                </span>
                {c.status === 'pendente' ? (
                  <span className="acts">
                    <button
                      className="btn btn--accept btn--sm"
                      onClick={() => aceitar.mutate(c.id)}
                      disabled={aceitar.isPending}
                    >
                      Aceitar
                    </button>
                    <button
                      className="btn btn--danger-soft btn--sm"
                      onClick={() => recusar.mutate(c.id)}
                      disabled={recusar.isPending}
                    >
                      Recusar
                    </button>
                  </span>
                ) : (
                  <span className={`tag ${c.status === 'aceito' ? '' : 'tag--muted'}`}>{STATUS[c.status]}</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  )
}
