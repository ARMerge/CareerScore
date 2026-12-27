import type { ReactNode } from 'react'

interface Aba<Id extends string> {
  id: Id
  rotulo: string
  marca?: ReactNode
}

interface AbasProps<Id extends string> {
  rotulo: string
  itens: Aba<Id>[]
  atual: Id
  onSelecionar: (id: Id) => void
}

/** Seletor segmentado de telas ou partes de uma tela. */
export function Abas<Id extends string>({ rotulo, itens, atual, onSelecionar }: AbasProps<Id>) {
  return (
    <nav aria-label={rotulo} className="flex flex-wrap gap-1 rounded-lg border border-line-soft bg-canvas-raised p-1">
      {itens.map((item) => (
        <button
          key={item.id}
          type="button"
          aria-current={item.id === atual ? 'page' : undefined}
          onClick={() => onSelecionar(item.id)}
          className={`min-h-9 cursor-pointer whitespace-nowrap rounded px-4 py-2 text-[13px] transition-colors ${
            item.id === atual ? 'bg-canvas-elevated font-semibold text-ink' : 'font-medium text-ink-soft hover:text-ink'
          }`}
        >
          {item.rotulo}
          {item.marca}
        </button>
      ))}
    </nav>
  )
}
