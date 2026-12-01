import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { criarCliente } from './consultas'
import { Layout } from './componentes/Layout'
import AjustesCasa from './paginas/AjustesCasa'
import Admin from './paginas/Admin'
import Aparelho from './paginas/Aparelho'
import Calculadora from './paginas/Calculadora'
import Cadastro from './paginas/Cadastro'
import Casas from './paginas/Casas'
import ContasDeLuz from './paginas/ContasDeLuz'
import Convites from './paginas/Convites'
import Entrar from './paginas/Entrar'
import EsqueciSenha from './paginas/EsqueciSenha'
import Familia from './paginas/Familia'
import Inicio from './paginas/Inicio'
import MinhaConta from './paginas/MinhaConta'
import NaoEncontrada from './paginas/NaoEncontrada'
import NovoAparelho from './paginas/NovoAparelho'
import Painel from './paginas/Painel'
import RedefinirSenha from './paginas/RedefinirSenha'
import { ProvedorSessao } from './sessao'

export function Rotas() {
  return (
    <Routes>
      <Route path="/entrar" element={<Entrar />} />
      <Route path="/cadastro" element={<Cadastro />} />
      <Route path="/esqueci-senha" element={<EsqueciSenha />} />
      <Route path="/redefinir-senha" element={<RedefinirSenha />} />
      <Route element={<Layout />}>
        <Route index element={<Inicio />} />
        <Route path="/casas" element={<Casas />} />
        <Route path="/casas/:casaId" element={<Painel />} />
        <Route path="/casas/:casaId/aparelhos/novo" element={<NovoAparelho />} />
        <Route path="/casas/:casaId/familia" element={<Familia />} />
        <Route path="/casas/:casaId/contas-de-luz" element={<ContasDeLuz />} />
        <Route path="/casas/:casaId/ajustes" element={<AjustesCasa />} />
        <Route path="/aparelhos/:aparelhoId" element={<Aparelho />} />
        <Route path="/convites" element={<Convites />} />
        <Route path="/calculadora" element={<Calculadora />} />
        <Route path="/conta" element={<MinhaConta />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="*" element={<NaoEncontrada />} />
      </Route>
    </Routes>
  )
}

const cliente = criarCliente()

export default function App() {
  return (
    <QueryClientProvider client={cliente}>
      <BrowserRouter>
        <ProvedorSessao>
          <Rotas />
        </ProvedorSessao>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
