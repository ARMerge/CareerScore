import type { PontuacaoDetalhes } from '../../types/models'
import { tomDaNota } from '../ui/tomDaNota'
import { categoriasPontuacao } from '../../services/benchmarkService'

const barra = { high: 'bg-score-high', mid: 'bg-score-mid', low: 'bg-score-low' }

export function ScoreBreakdownChart({ detalhes }: { detalhes: PontuacaoDetalhes }) {
  return (
    <div className="flex flex-col">
      {categoriasPontuacao.map((categoria) => {
        const detalhe = detalhes[categoria.chave]
        const valor = detalhe?.pontos ?? 0
        const maximo = detalhe?.maximo ?? categoria.maximo
        const percentual = Math.min(100, Math.round((valor / maximo) * 100))

        return (
          <div key={categoria.chave} className="border-t border-line-soft py-3">
            <div className="mb-1 flex items-center justify-between gap-3 text-sm">
              <span className="font-semibold">{detalhe?.titulo ?? categoria.label}</span>
              <span className="tabular-nums">
                {valor} de {maximo}
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-[var(--color-line-soft)]">
              <div
                className={`h-full origin-left animate-grow rounded-full ${barra[tomDaNota(percentual)]}`}
                style={{ width: `${percentual}%` }}
              />
            </div>
            {detalhe && (
              <div className="mt-2 grid gap-2 text-xs leading-relaxed text-[var(--color-muted)]">
                <p>{detalhe.justificativa}</p>
                {detalhe.evidencias.length > 0 && (
                  <p>
                    <strong className="text-[var(--color-ink-soft)]">Evidências:</strong>{' '}
                    {detalhe.evidencias.join(' ')}
                  </p>
                )}
                {detalhe.comoMelhorar.length > 0 && (
                  <p>
                    <strong className="text-[var(--color-ink-soft)]">Como melhorar:</strong>{' '}
                    {detalhe.comoMelhorar.join(' ')}
                  </p>
                )}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
