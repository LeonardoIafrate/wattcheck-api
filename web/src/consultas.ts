import { QueryClient } from '@tanstack/react-query'
import { ErroApi } from './api/cliente'

export function criarCliente() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
        // 401, 403 e 404 não melhoram tentando de novo
        retry: (tentativas, erro) =>
          !(erro instanceof ErroApi && erro.status >= 400 && erro.status < 500) && tentativas < 2,
      },
    },
  })
}
