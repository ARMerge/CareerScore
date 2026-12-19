import type { RecursoEstudo } from '../../data/recursosEstudo'

export function RecursosEstudoList({ recursos }: { recursos: RecursoEstudo[] }) {
  if (recursos.length === 0) {
    return <p className="text-sm text-[var(--color-muted)]">Nenhuma lacuna crítica identificada no momento.</p>
  }

  return (
    <div>
      {recursos.map((recurso) => (
        <div key={recurso.competencia} className="border-t border-line-soft py-3 text-sm">
          <p className="font-semibold">{recurso.competencia}</p>
          <p className="mt-1 text-ink-soft">{recurso.descricao}</p>
          <a href={recurso.url} target="_blank" rel="noreferrer" className="break-all text-xs text-primary-bright hover:underline">
            {recurso.url} ↗
          </a>
        </div>
      ))}
    </div>
  )
}
