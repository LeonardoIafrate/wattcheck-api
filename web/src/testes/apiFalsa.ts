import { vi } from 'vitest'

type Resposta = { status?: number; corpo?: unknown }
type Rota = (url: URL, init: RequestInit) => Resposta | undefined

/** Troca o fetch por respostas prontas, por método e caminho: { 'GET /residencias': {...} }. */
export function apiFalsa(rotas: Record<string, Resposta | Rota>) {
  const chamadas: { metodo: string; caminho: string; init: RequestInit }[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (endereco: string, init: RequestInit = {}) => {
      const url = new URL(endereco)
      const metodo = init.method ?? 'GET'
      chamadas.push({ metodo, caminho: url.pathname + url.search, init })
      const rota = rotas[`${metodo} ${url.pathname}`]
      const resposta = (typeof rota === 'function' ? rota(url, init) : rota) ?? {
        status: 404,
        corpo: { detail: 'Não encontrado' },
      }
      const status = resposta.status ?? 200
      return new Response(status === 204 ? null : JSON.stringify(resposta.corpo ?? null), {
        status,
        headers: { 'Content-Type': 'application/json' },
      })
    }),
  )
  return chamadas
}
