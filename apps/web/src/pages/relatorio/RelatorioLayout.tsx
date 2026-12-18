import { Link, useLocation } from 'react-router'
import { itensNavegacao } from '../../config/navegacao'
import { useAnalise } from '../../hooks/useAnalise'
import { Card } from '../../components/ui/Card'

/**
 * Mantém todas as telas do relatório montadas e mostra só a da rota atual.
 * Assim o estado (simulador, edição do currículo) sobrevive à navegação e a
 * impressão sai completa.
 */
export function RelatorioLayout() {
  const { resultado } = useAnalise()
  const { pathname } = useLocation()

  if (!resultado) {
    return (
      <Card>
        <h2 className="font-display text-lg font-semibold">Complete seu perfil primeiro</h2>
        <p className="mt-1 text-sm text-ink-soft">
          Preencha os dados obrigatórios e gere sua análise para ver esta tela.
        </p>
        <Link
          to="/perfil"
          className="mt-4 inline-flex min-h-10 items-center rounded-lg bg-primary-strong px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong-hover"
        >
          Ir para meu perfil
        </Link>
      </Card>
    )
  }

  return (
    <div key={resultado.analise.idAnalise}>
      {itensNavegacao.map(({ id, rota, componente: Tela, somenteCurriculo }) =>
        Tela ? (
          <div
            key={id}
            className={somenteCurriculo ? 'print-reveal curriculo-tab' : 'print-reveal'}
            data-tela={id}
            data-active={pathname === rota ? 'true' : 'false'}
          >
            <Tela resultado={resultado} />
          </div>
        ) : null,
      )}
    </div>
  )
}
