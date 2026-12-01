import { useId, useState, type InputHTMLAttributes, type ReactNode } from 'react'
import { Icone } from './Icone'

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  rotulo: string
  erro?: string
  ajuda?: ReactNode
  unidade?: string
}

/** Rótulo, campo e a mensagem de erro que a API mandou para ele. */
export function Campo({ rotulo, erro, ajuda, unidade, ...input }: Props) {
  const id = useId()
  const [mostrar, setMostrar] = useState(false)
  const senha = input.type === 'password'
  const descricao = erro ? `${id}-erro` : ajuda ? `${id}-ajuda` : undefined
  const classe = unidade ? 'with-unit' : senha ? 'with-eye' : undefined
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <div className={classe}>
        <input
          id={id}
          aria-invalid={erro ? true : undefined}
          aria-describedby={descricao}
          {...input}
          type={senha && mostrar ? 'text' : input.type}
        />
        {unidade && <span>{unidade}</span>}
        {senha && (
          <button
            type="button"
            className="eye"
            aria-label={mostrar ? 'Esconder senha' : 'Mostrar senha'}
            aria-pressed={mostrar}
            onClick={() => setMostrar((m) => !m)}
          >
            <Icone nome={mostrar ? 'olhoFechado' : 'olho'} />
          </button>
        )}
      </div>
      {erro ? (
        <small className="field__erro" id={descricao}>
          {erro}
        </small>
      ) : (
        ajuda && <small id={descricao}>{ajuda}</small>
      )}
    </div>
  )
}

interface PropsSelecao {
  rotulo: string
  valor: string
  aoMudar: (valor: string) => void
  children: ReactNode
  erro?: string
  ajuda?: ReactNode
  desabilitado?: boolean
}

export function Selecao({ rotulo, valor, aoMudar, children, erro, ajuda, desabilitado }: PropsSelecao) {
  const id = useId()
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <select
        id={id}
        value={valor}
        onChange={(e) => aoMudar(e.target.value)}
        aria-invalid={erro ? true : undefined}
        disabled={desabilitado}
      >
        {children}
      </select>
      {erro ? <small className="field__erro">{erro}</small> : ajuda && <small>{ajuda}</small>}
    </div>
  )
}
