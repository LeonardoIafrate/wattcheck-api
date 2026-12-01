// O que o navegador lembra entre visitas, além do token

/** A última casa aberta: o login volta direto para ela. */
const CHAVE_CASA = 'wattcheck.casa'
export const ultimaCasa = {
  ler: () => Number(localStorage.getItem(CHAVE_CASA)) || null,
  salvar: (id: number) => localStorage.setItem(CHAVE_CASA, String(id)),
}
