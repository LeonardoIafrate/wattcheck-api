// As mesmas regras de senha da API (app/validacao.py), para mostrar enquanto a pessoa digita

export const REGRAS_SENHA: { texto: string; ok: (senha: string) => boolean }[] = [
  { texto: '8 caracteres ou mais', ok: (s) => s.length >= 8 },
  { texto: 'uma letra maiúscula', ok: (s) => /[A-Z]/.test(s) },
  { texto: 'uma letra minúscula', ok: (s) => /[a-z]/.test(s) },
  { texto: 'um número', ok: (s) => /\d/.test(s) },
  { texto: 'um caractere especial', ok: (s) => /[^A-Za-z0-9]/.test(s) },
]

export const senhaForte = (senha: string) => REGRAS_SENHA.every((r) => r.ok(senha))
