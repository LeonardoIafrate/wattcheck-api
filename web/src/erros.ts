import { ErroApi } from './api/cliente'

/** As mensagens de validação da API, por campo (vazio se o erro não for de validação). */
export function camposComErro(erro: unknown): Record<string, string> {
  return erro instanceof ErroApi ? erro.campos : {}
}
