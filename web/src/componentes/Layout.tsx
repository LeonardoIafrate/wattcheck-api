import { useQuery } from '@tanstack/react-query'
import { Navigate, NavLink, Outlet, useLocation, useParams } from 'react-router-dom'
import { casas, convites } from '../api'
import { iniciais } from '../formato'
import { ultimaCasa } from '../locais'
import { useSessao } from '../sessao-contexto'
import { Carregando } from './Aviso'
import { Icone, type NomeIcone } from './Icone'

function Item({
  para,
  icone,
  children,
  fim,
}: {
  para: string
  icone: NomeIcone
  children: React.ReactNode
  fim?: boolean
}) {
  return (
    <li>
      <NavLink to={para} end={fim}>
        <Icone nome={icone} />
        {children}
      </NavLink>
    </li>
  )
}

/** A moldura das telas logadas: menu lateral (ou de cima, no celular) e o conteúdo. */
export function Layout() {
  const { usuario, logado, carregando, sair } = useSessao()
  const local = useLocation()
  const { casaId } = useParams()
  const minhasCasas = useQuery({ queryKey: ['casas'], queryFn: casas.listar, enabled: logado })
  const pendentes = useQuery({
    queryKey: ['convites', 'recebidos', true],
    queryFn: () => convites.recebidos(true),
    enabled: logado,
  })

  if (!logado) return <Navigate to="/entrar" replace state={{ de: local.pathname }} />
  if (carregando || !usuario) return <Carregando />

  const atual = casaId ? Number(casaId) : ultimaCasa.ler()
  const casa = minhasCasas.data?.find((c) => c.id === atual) ?? minhasCasas.data?.[0]
  const qtdConvites = pendentes.data?.length ?? 0

  return (
    <div className="shell">
      <a className="pular" href="#conteudo">
        Pular para o conteúdo
      </a>
      <aside className="side" aria-label="Menu do WattCheck">
        <NavLink className="logo" to="/">
          <span className="logo__marca" aria-hidden="true">
            W
          </span>
          WattCheck
        </NavLink>
        <nav aria-label="Seções">
          {casa && (
            <>
              <h2 className="side__titulo">{casa.nome}</h2>
              <ul>
                <Item para={`/casas/${casa.id}`} icone="painel" fim>
                  Painel
                </Item>
                <Item para={`/casas/${casa.id}/familia`} icone="familia">
                  Família
                </Item>
                <Item para={`/casas/${casa.id}/contas-de-luz`} icone="recibo">
                  Contas de luz
                </Item>
                {casa.sou_dono && (
                  <Item para={`/casas/${casa.id}/ajustes`} icone="ajustes">
                    Ajustes da casa
                  </Item>
                )}
              </ul>
            </>
          )}
          <h2 className="side__titulo">Geral</h2>
          <ul>
            <Item para="/casas" icone="casas" fim>
              Minhas casas
            </Item>
            <li>
              <NavLink to="/convites">
                <Icone nome="convite" />
                Convites
                {qtdConvites > 0 && (
                  <span className="count" aria-label={`${qtdConvites} pendentes`}>
                    {qtdConvites}
                  </span>
                )}
              </NavLink>
            </li>
            <Item para="/calculadora" icone="calculadora">
              Calculadora
            </Item>
            {usuario.papel === 'admin' && (
              <Item para="/admin" icone="escudo">
                Administração
              </Item>
            )}
          </ul>
        </nav>
        <div className="me">
          <span className="av" aria-hidden="true">
            {iniciais(usuario.nome)}
          </span>
          <span>
            {usuario.nome}
            <small>
              <NavLink to="/conta">Minha conta</NavLink> ·{' '}
              <button type="button" className="link" onClick={sair}>
                Sair
              </button>
            </small>
          </span>
        </div>
      </aside>
      <main className="main" id="conteudo">
        <Outlet />
      </main>
    </div>
  )
}
