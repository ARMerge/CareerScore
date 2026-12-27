import { Link } from 'react-router'
import { Card } from './ui/Card'

/** Aviso das telas que dependem de uma análise ainda não gerada. */
export function PedirPerfil() {
  return (
    <Card>
      <h2 className="font-display text-lg font-bold">Complete seu perfil primeiro</h2>
      <p className="mt-1 text-sm text-ink-soft">Preencha os dados obrigatórios e gere sua análise para ver esta tela.</p>
      <Link
        to="/perfil"
        className="mt-4 inline-flex min-h-10 items-center rounded-lg bg-primary-strong px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong-hover"
      >
        Ir para meu perfil
      </Link>
    </Card>
  )
}
