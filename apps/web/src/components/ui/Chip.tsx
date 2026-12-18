interface ChipProps {
  marcado: boolean
  onClick: () => void
  children: string
}

/** Opção que liga e desliga, usada no lugar de caixas e botões de rádio. */
export function Chip({ marcado, onClick, children }: ChipProps) {
  return (
    <button
      type="button"
      aria-pressed={marcado}
      onClick={onClick}
      className={`min-h-10 cursor-pointer rounded border px-4 py-2 text-[13px] transition-colors ${
        marcado
          ? 'border-line bg-canvas-elevated font-semibold text-ink'
          : 'border-line font-medium text-ink-soft hover:text-ink'
      }`}
    >
      {marcado ? '✓ ' : ''}
      {children}
    </button>
  )
}
