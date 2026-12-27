import type { RecursoEstudo } from '../../data/recursosEstudo'

const nomeDoSite = (url: string) => new URL(url).hostname.replace(/^www\./, '')

export function RecursosEstudoList({ recursos }: { recursos: RecursoEstudo[] }) {
  if (recursos.length === 0) {
    return <p className="text-sm text-[var(--color-muted)]">Nenhuma lacuna crítica identificada no momento.</p>
  }

  return (
    <div>
      {recursos.map((recurso) => (
        <div key={recurso.competencia} className="break-inside-avoid border-t border-line-soft py-3 text-sm print:py-1.5">
          <p className="font-semibold">{recurso.competencia}</p>
          <p className="mt-1 text-ink-soft">{recurso.descricao}</p>
          <a href={recurso.url} target="_blank" rel="noreferrer" className="break-words text-xs text-primary-bright hover:underline">
            {nomeDoSite(recurso.url)} ↗
          </a>
        </div>
      ))}
    </div>
  )
}
