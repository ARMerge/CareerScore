import type { Ref } from 'react'
import { Menu } from 'lucide-react'
import { Marca } from './Sidebar'

interface TopbarProps {
  pontuacao: number | null
  menuAberto: boolean
  onAbrirMenu: () => void
  botaoMenuRef: Ref<HTMLButtonElement>
}

/** Barra do topo, só em telas estreitas. */
export function Topbar({ pontuacao, menuAberto, onAbrirMenu, botaoMenuRef }: TopbarProps) {
  return (
    <div className="sticky top-0 z-30 flex items-center justify-between border-b border-line-soft bg-canvas px-4 py-3 lg:hidden print:hidden">
      <div className="flex items-center gap-2.5">
        <Marca />
        <span className="font-display font-bold">CareerScore</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="rounded bg-primary-soft px-2 py-1 text-xs font-semibold text-primary-bright">
          {pontuacao === null ? 'Sem análise' : `Score ${pontuacao}`}
        </span>
        <button
          ref={botaoMenuRef}
          type="button"
          onClick={onAbrirMenu}
          aria-expanded={menuAberto}
          aria-controls="menu-lateral"
          className="flex min-h-10 cursor-pointer items-center gap-1 rounded-lg px-2 text-xs text-ink-soft"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
          Menu
        </button>
      </div>
    </div>
  )
}
