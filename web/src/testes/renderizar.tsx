import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Rotas } from '../App'
import { criarCliente } from '../consultas'
import { ProvedorSessao } from '../sessao'

/** Abre o app inteiro numa rota, com a API falsa já configurada. */
export function abrir(rota: string) {
  const cliente = criarCliente()
  cliente.setDefaultOptions({ queries: { retry: false } })
  return render(
    <QueryClientProvider client={cliente}>
      <MemoryRouter initialEntries={[rota]}>
        <ProvedorSessao>
          <Rotas />
        </ProvedorSessao>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}
