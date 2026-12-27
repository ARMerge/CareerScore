import type { AtsAnalysisResult } from '../../types/engine'
import { tomDaNota } from '../ui/tomDaNota'

const barra = { high: 'bg-score-high', mid: 'bg-score-mid', low: 'bg-score-low' }

export function AtsCompatibilityCard({ resultado }: { resultado: AtsAnalysisResult }) {
  // Explicação repetida aparece uma vez, acima da lista, e não em cada linha.
  const porTexto = new Map<string, string[]>()
  for (const { justificativa, nome } of resultado.categorias) {
    porTexto.set(justificativa, [...(porTexto.get(justificativa) ?? []), nome])
  }
  const repetidas = [...porTexto].filter(([, nomes]) => nomes.length > 1)

  return (
    <div className="flex flex-col gap-4">
      <p className="-mt-3 text-xs text-muted">ATS: programas que filtram currículos antes de uma pessoa ler.</p>
      <p className="font-display text-4xl font-bold">
        {resultado.notaGeral}
        <span className="text-sm text-muted"> de 100</span>
      </p>
      <p className="text-sm text-ink-soft">{resultado.resumo}</p>

      {!resultado.baseadoEmTexto && (
        <p className="rounded-lg bg-[var(--color-well)] p-3 text-xs text-[var(--color-muted)]">
          ⚠️ Nota estimada apenas com os dados do formulário, sem o conteúdo real do currículo — menos precisa que
          uma análise com texto. Veja a categoria "Estrutura" abaixo para o motivo específico.
        </p>
      )}

      {repetidas.map(([texto, nomes]) => (
        <p key={texto} className="text-sm text-ink-soft">
          <span className="font-semibold">
            {nomes.length === resultado.categorias.length ? 'Em todas as categorias' : `Em ${nomes.join(', ')}`}:
          </span>{' '}
          {texto}
        </p>
      ))}

      <ul>
        {resultado.categorias.map((categoria) => (
          <li key={categoria.chave} className="border-t border-line-soft py-3">
            <div className="mb-1 flex items-center justify-between gap-3">
              <span className="text-sm font-medium text-[var(--color-ink)]">{categoria.nome}</span>
              <span className="text-sm tabular-nums">{categoria.nota}/10</span>
            </div>
            <div className="mb-1 h-2 overflow-hidden rounded-full bg-line-soft">
              <div
                className={`h-full origin-left animate-grow rounded-full ${barra[tomDaNota(categoria.nota * 10)]}`}
                style={{ width: `${categoria.nota * 10}%` }}
              />
            </div>
            {porTexto.get(categoria.justificativa)?.length === 1 && (
              <p className="mt-1 text-sm text-[var(--color-ink-soft)]">{categoria.justificativa}</p>
            )}
            {categoria.recomendacoes.length > 0 && (
              <ul className="mt-2 flex flex-col gap-1">
                {categoria.recomendacoes.map((recomendacao) => (
                  <li key={recomendacao} className="text-xs text-[var(--color-muted)]">
                    • {recomendacao}
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}
