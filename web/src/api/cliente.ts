// Chamadas HTTP para a API, com o token de login e mensagens de erro em português

export const API_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/$/, '')

const CHAVE_TOKEN = 'wattcheck.token'

export const token = {
  ler: () => localStorage.getItem(CHAVE_TOKEN),
  salvar: (valor: string) => localStorage.setItem(CHAVE_TOKEN, valor),
  apagar: () => localStorage.removeItem(CHAVE_TOKEN),
}

/** Erro devolvido pela API. `campos` traz as mensagens de validação (422) por campo. */
export class ErroApi extends Error {
  status: number
  campos: Record<string, string>

  constructor(status: number, mensagem: string, campos: Record<string, string> = {}) {
    super(mensagem)
    this.status = status
    this.campos = campos
  }
}

interface ErroValidacao {
  loc: (string | number)[]
  msg: string
}

/** O FastAPI manda `detail` como texto ou como lista de erros de validação. */
export function lerErro(status: number, corpo: unknown): ErroApi {
  const detail = (corpo as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return new ErroApi(status, detail)
  if (Array.isArray(detail)) {
    const campos: Record<string, string> = {}
    for (const erro of detail as ErroValidacao[]) {
      const campo = String(erro.loc[erro.loc.length - 1])
      campos[campo] ??= erro.msg.replace(/^Value error, /, '')
    }
    return new ErroApi(status, 'Confira os campos destacados.', campos)
  }
  if (status === 429) return new ErroApi(status, 'Muitas tentativas. Espere alguns minutos.')
  return new ErroApi(status, 'Algo deu errado. Tente de novo em instantes.')
}

type Consulta = Record<string, string | number | boolean | null | undefined>

function montarUrl(caminho: string, consulta?: Consulta) {
  // Com VITE_API_URL=/api (docker), o endereço é relativo ao próprio site
  const url = new URL(API_URL + caminho, window.location.origin)
  for (const [chave, valor] of Object.entries(consulta ?? {})) {
    if (valor !== undefined && valor !== null && valor !== '') url.searchParams.set(chave, String(valor))
  }
  return url.toString()
}

/** Avisado quando a API responde 401 com um token salvo: o login venceu. */
let aoExpirar: () => void = () => {}
export function quandoLoginExpirar(fn: () => void) {
  aoExpirar = fn
}

interface Opcoes {
  metodo?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  corpo?: unknown
  consulta?: Consulta
  formulario?: URLSearchParams
}

export async function chamar<T>(caminho: string, opcoes: Opcoes = {}): Promise<T> {
  const cabecalhos: Record<string, string> = {}
  const salvo = token.ler()
  if (salvo) cabecalhos.Authorization = `Bearer ${salvo}`

  let body: BodyInit | undefined
  if (opcoes.formulario) {
    body = opcoes.formulario
  } else if (opcoes.corpo !== undefined) {
    cabecalhos['Content-Type'] = 'application/json'
    body = JSON.stringify(opcoes.corpo)
  }

  let resposta: Response
  try {
    resposta = await fetch(montarUrl(caminho, opcoes.consulta), {
      method: opcoes.metodo ?? 'GET',
      headers: cabecalhos,
      body,
    })
  } catch {
    throw new ErroApi(0, 'Não foi possível falar com a API. Ela está rodando?')
  }

  if (resposta.status === 204) return undefined as T
  const corpo = await resposta.json().catch(() => null)
  if (!resposta.ok) {
    if (resposta.status === 401 && salvo && caminho !== '/auth/login') aoExpirar()
    throw lerErro(resposta.status, corpo)
  }
  return corpo as T
}
