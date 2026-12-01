import { useEffect, useRef, type ReactNode } from 'react'

interface Props {
  aberto: boolean
  titulo: string
  children: ReactNode
  confirmar: string
  perigo?: boolean
  ocupado?: boolean
  aoConfirmar: () => void
  aoFechar: () => void
}

/** Pergunta antes de algo que não dá para desfazer, como excluir. */
export function Confirmar({ aberto, titulo, children, confirmar, perigo, ocupado, aoConfirmar, aoFechar }: Props) {
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialogo = ref.current
    if (!dialogo) return
    if (aberto && !dialogo.open) dialogo.showModal?.()
    if (!aberto && dialogo.open) dialogo.close?.()
  }, [aberto])

  return (
    <dialog ref={ref} className="dlg" onClose={aoFechar} aria-labelledby="dlg-titulo">
      {aberto && (
        <>
          <div className="dlg__body">
            <h2 id="dlg-titulo">{titulo}</h2>
            {children}
          </div>
          <div className="dlg__foot">
            <button type="button" className="btn btn--secondary" onClick={aoFechar}>
              Cancelar
            </button>
            <button
              type="button"
              className={`btn ${perigo ? 'btn--danger' : 'btn--primary'}`}
              onClick={aoConfirmar}
              disabled={ocupado}
            >
              {confirmar}
            </button>
          </div>
        </>
      )}
    </dialog>
  )
}
