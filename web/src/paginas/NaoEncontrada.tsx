import { Link } from 'react-router-dom'

export default function NaoEncontrada() {
  return (
    <div className="top">
      <div>
        <h1>Página não encontrada</h1>
        <p>
          O endereço não existe ou você não tem acesso a ele. <Link to="/">Voltar para o painel</Link>
        </p>
      </div>
    </div>
  )
}
