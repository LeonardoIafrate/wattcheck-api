// Um atalho para cada rota da API

import { chamar } from './cliente'
import type {
  Aparelho,
  AparelhoDados,
  Bandeira,
  ConsumoAparelho,
  ConsumoCasa,
  ContaLuz,
  ContaResumo,
  ContasPagina,
  Convite,
  Direcao,
  Membro,
  NovaConta,
  Ordem,
  PotenciaEstimada,
  Residencia,
  ResidenciaDados,
  TarifasDoEstado,
  Usuario,
} from './tipos'

export const auth = {
  entrar: (email: string, senha: string) =>
    chamar<{ access_token: string }>('/auth/login', {
      metodo: 'POST',
      formulario: new URLSearchParams({ username: email, password: senha }),
    }),
  registrar: (dados: NovaConta) => chamar<Usuario>('/auth/registro', { metodo: 'POST', corpo: dados }),
  esqueciSenha: (email: string) =>
    chamar<{ mensagem: string }>('/auth/esqueci-senha', { metodo: 'POST', corpo: { email } }),
  redefinirSenha: (codigo: string, nova_senha: string) =>
    chamar<void>('/auth/redefinir-senha', { metodo: 'POST', corpo: { codigo, nova_senha } }),
}

export const conta = {
  minha: () => chamar<Usuario>('/usuarios/me'),
  alterar: (dados: Partial<Pick<Usuario, 'nome' | 'email' | 'data_nascimento'>>) =>
    chamar<Usuario>('/usuarios/me', { metodo: 'PATCH', corpo: dados }),
  trocarSenha: (senha_atual: string, nova_senha: string) =>
    chamar<void>('/usuarios/me/senha', { metodo: 'PUT', corpo: { senha_atual, nova_senha } }),
  excluir: () => chamar<void>('/usuarios/me', { metodo: 'DELETE' }),
}

export interface FiltroAparelhos {
  busca?: string
  ordem?: Ordem
  direcao?: Direcao
}

export interface FiltroConsumo extends FiltroAparelhos {
  dias?: number
  tarifa?: number | null
  bandeira?: Bandeira
}

const casa = (id: number) => `/residencias/${id}`

export const casas = {
  listar: () => chamar<Residencia[]>('/residencias'),
  buscar: (id: number) => chamar<Residencia>(casa(id)),
  criar: (dados: ResidenciaDados) => chamar<Residencia>('/residencias', { metodo: 'POST', corpo: dados }),
  alterar: (id: number, dados: Partial<ResidenciaDados>) =>
    chamar<Residencia>(casa(id), { metodo: 'PATCH', corpo: dados }),
  excluir: (id: number) => chamar<void>(casa(id), { metodo: 'DELETE' }),
  passarDono: (id: number, usuario_id: number) =>
    chamar<Residencia>(`${casa(id)}/dono`, { metodo: 'PUT', corpo: { usuario_id } }),
  membros: (id: number) => chamar<Membro[]>(`${casa(id)}/membros`),
  removerMembro: (id: number, usuarioId: number) =>
    chamar<void>(`${casa(id)}/membros/${usuarioId}`, { metodo: 'DELETE' }),
  convites: (id: number) => chamar<Convite[]>(`${casa(id)}/convites`),
  convidar: (id: number, email: string) =>
    chamar<Convite>(`${casa(id)}/convites`, { metodo: 'POST', corpo: { email } }),
  aparelhos: (id: number, filtro: FiltroAparelhos = {}) =>
    chamar<Aparelho[]>(`${casa(id)}/eletrodomesticos`, { consulta: { ...filtro } }),
  cadastrarAparelho: (id: number, dados: AparelhoDados) =>
    chamar<Aparelho>(`${casa(id)}/eletrodomesticos`, { metodo: 'POST', corpo: dados }),
  consumo: (id: number, filtro: FiltroConsumo = {}) =>
    chamar<ConsumoCasa>(`${casa(id)}/consumo`, { consulta: { ...filtro } }),
  contasDeLuz: (id: number) => chamar<ContaLuz[]>(`${casa(id)}/contas-de-luz`),
  registrarContaDeLuz: (id: number, dados: { mes: string; kwh: number; valor_reais: number | null }) =>
    chamar<ContaLuz>(`${casa(id)}/contas-de-luz`, { metodo: 'POST', corpo: dados }),
  alterarContaDeLuz: (id: number, mes: string, dados: { kwh?: number; valor_reais?: number | null }) =>
    chamar<ContaLuz>(`${casa(id)}/contas-de-luz/${mes}`, { metodo: 'PATCH', corpo: dados }),
  excluirContaDeLuz: (id: number, mes: string) =>
    chamar<void>(`${casa(id)}/contas-de-luz/${mes}`, { metodo: 'DELETE' }),
}

export const convites = {
  recebidos: (apenasPendentes: boolean) =>
    chamar<Convite[]>('/convites', { consulta: { apenas_pendentes: apenasPendentes } }),
  aceitar: (id: number) => chamar<Convite>(`/convites/${id}/aceitar`, { metodo: 'POST' }),
  recusar: (id: number) => chamar<Convite>(`/convites/${id}/recusar`, { metodo: 'POST' }),
  cancelar: (id: number) => chamar<void>(`/convites/${id}`, { metodo: 'DELETE' }),
}

export const aparelhos = {
  buscar: (id: number) => chamar<Aparelho>(`/eletrodomesticos/${id}`),
  alterar: (id: number, dados: Partial<AparelhoDados>) =>
    chamar<Aparelho>(`/eletrodomesticos/${id}`, { metodo: 'PATCH', corpo: dados }),
  excluir: (id: number) => chamar<void>(`/eletrodomesticos/${id}`, { metodo: 'DELETE' }),
  consumo: (id: number, filtro: { dias?: number; bandeira?: Bandeira; tarifa?: number | null } = {}) =>
    chamar<ConsumoAparelho>(`/eletrodomesticos/${id}/consumo`, { consulta: { ...filtro } }),
}

export const tarifas = {
  doEstado: (uf: string) => chamar<TarifasDoEstado>('/tarifas', { consulta: { uf } }),
}

export const calculos = {
  potencia: (consumo_kwh_mes: number, horas_por_dia: number) =>
    chamar<PotenciaEstimada>('/calculos/potencia', { consulta: { consumo_kwh_mes, horas_por_dia } }),
}

export const admin = {
  contas: (busca: string, limit: number, offset: number) =>
    chamar<ContasPagina>('/admin/contas', { consulta: { busca, limit, offset } }),
  alterarStatus: (id: number, ativo: boolean) =>
    chamar<ContaResumo>(`/admin/contas/${id}`, { metodo: 'PATCH', corpo: { ativo } }),
  excluir: (id: number) => chamar<void>(`/admin/contas/${id}`, { metodo: 'DELETE' }),
  criarAdmin: (dados: NovaConta) => chamar<ContaResumo>('/admin/admins', { metodo: 'POST', corpo: dados }),
}
