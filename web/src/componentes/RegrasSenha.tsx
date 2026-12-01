import { REGRAS_SENHA } from '../senha'

export function RegrasSenha({ senha }: { senha: string }) {
  return (
    <ul className="rules" aria-label="Regras da senha">
      {REGRAS_SENHA.map((regra) => {
        const ok = regra.ok(senha)
        return (
          <li key={regra.texto} className={ok ? 'ok' : undefined}>
            {regra.texto}
            <span className="sr-only">{ok ? ' (ok)' : ' (falta)'}</span>
          </li>
        )
      })}
    </ul>
  )
}
