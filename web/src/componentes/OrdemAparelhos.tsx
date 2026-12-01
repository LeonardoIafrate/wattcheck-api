import { ORDENS } from '../dados'

interface Props {
  busca: string
  ordem: string
  aoBuscar: (busca: string) => void
  aoOrdenar: (id: string) => void
}

/** Busca por nome, marca ou modelo e a ordem da lista. Quem filtra e ordena é a API. */
export function OrdemAparelhos({ busca, ordem, aoBuscar, aoOrdenar }: Props) {
  return (
    <div className="filtros">
      <label className="busca">
        <span className="sr-only">Buscar aparelho</span>
        <input
          type="search"
          placeholder="Buscar por nome, marca ou modelo"
          value={busca}
          maxLength={60}
          onChange={(e) => aoBuscar(e.target.value)}
        />
      </label>
      <label className="ordem">
        <span className="sr-only">Ordenar</span>
        <select value={ordem} onChange={(e) => aoOrdenar(e.target.value)}>
          {ORDENS.map((o) => (
            <option key={o.id} value={o.id}>
              {o.nome}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
