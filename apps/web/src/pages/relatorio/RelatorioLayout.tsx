import { useLocation } from 'react-router'
import { itensNavegacao } from '../../config/navegacao'
import { useAnalise } from '../../hooks/useAnalise'
import { PedirPerfil } from '../../components/PedirPerfil'

/**
 * Mantém todas as telas do relatório montadas e mostra só a da rota atual.
 * Assim o estado (simulador, edição do currículo) sobrevive à navegação e a
 * impressão sai completa.
 */
export function RelatorioLayout() {
  const { resultado } = useAnalise()
  const { pathname } = useLocation()

  if (!resultado) {
    return <PedirPerfil />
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
