import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

/** Tela de login e cadastro: formulário de um lado, um resumo do painel do outro. */
export function MolduraLogin({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <div className="auth">
      <main className="auth__form">
        <Link className="logo" to="/entrar">
          <span className="logo__marca" aria-hidden="true">
            W
          </span>
          WattCheck
        </Link>
        <h1>{titulo}</h1>
        {children}
      </main>
      <aside className="auth__art" aria-hidden="true">
        <h2>A conta do mês, aparelho por aparelho</h2>
        <div className="kpis kpis--2">
          <div className="kpi kpi--main">
            <span>Conta estimada</span>
            <strong>R$ 305,97</strong>
            <small>novembro, 30 dias</small>
          </div>
          <div className="kpi">
            <span>Consumo</span>
            <strong>387,3 kWh</strong>
            <small>9 aparelhos</small>
          </div>
          <div className="kpi">
            <span>Maior gasto</span>
            <strong>38%</strong>
            <small>ar-condicionado</small>
          </div>
          <div className="kpi">
            <span>Família</span>
            <strong>3</strong>
            <small>pessoas na casa</small>
          </div>
        </div>
      </aside>
    </div>
  )
}
