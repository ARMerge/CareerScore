import { useRef } from 'react'
import { Link, useLocation } from 'react-router'
import { Lock, RotateCcw, X } from 'lucide-react'
import { itensNavegacao } from '../../config/navegacao'
import { useAnalise } from '../../hooks/useAnalise'
import { usePerfil } from '../../hooks/usePerfil'
import { useFocoPreso } from '../../hooks/useFocoPreso'

export function Marca() {
  return (
    <svg className="h-8 w-8 shrink-0" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <path d="M14 3.5A10.5 10.5 0 1 0 24.5 14" stroke="var(--color-primary)" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M14 8.5A5.5 5.5 0 1 0 19.5 14" stroke="var(--color-primary-bright)" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="14" cy="14" r="2" fill="var(--color-ink)" />
    </svg>
  )
}

const linha = 'flex min-h-10 w-full items-center gap-3 rounded-lg px-3 text-left text-sm'

interface SidebarProps {
  aberto: boolean
  onFechar: () => void
}

export function Sidebar({ aberto, onFechar }: SidebarProps) {
  const { pathname } = useLocation()
  const { resultado, reiniciar } = useAnalise()
  const { candidato } = usePerfil()
  const menuRef = useRef<HTMLElement>(null)
  useFocoPreso(menuRef, aberto)
  const nome = candidato.nome.trim()
  const iniciais = nome ? nome.split(/\s+/).slice(0, 2).map((p) => p[0]).join('').toUpperCase() : '?'
  const objetivo = candidato.objetivoProfissional.modo === 'exploracao'
    ? 'Explorando caminhos'
    : candidato.objetivoProfissional.opcoes[0]?.cargoOuArea.trim() || 'Perfil em preenchimento'

  return (
    <aside
      id="menu-lateral"
      ref={menuRef}
      role={aberto ? 'dialog' : undefined}
      aria-modal={aberto || undefined}
      aria-label={aberto ? 'Menu' : undefined}
      className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col justify-between overflow-y-auto border-r border-line-soft bg-canvas-raised transition-transform duration-200 lg:visible lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 print:hidden ${
        aberto ? 'visible translate-x-0' : 'invisible -translate-x-full'
      }`}
    >
      <div>
        <div className="flex items-center justify-between border-b border-line-soft pr-2">
          <Link to="/" className="flex items-center gap-3 px-5 py-5" aria-label="CareerScore: ir para a página inicial">
            <Marca />
            <span>
              <span className="font-display block font-bold leading-none">CareerScore</span>
              <span className="mt-1 block text-[0.6875rem] text-muted">Inteligência de carreira</span>
            </span>
          </Link>
          <button type="button" onClick={onFechar} className="p-2 text-muted lg:hidden" aria-label="Fechar menu">
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <nav className="space-y-1 p-3" aria-label="Principal">
          {itensNavegacao.map((item, i) => {
            const atual = pathname === item.rota || pathname.startsWith(`${item.rota}/`)
              // o processamento faz parte do preenchimento do perfil
              || (item.id === 'perfil' && pathname === '/processando')
            const bloqueado = item.bloqueadoAte === 'analise' && !resultado
            const Icone = item.icone
            return (
              <div key={item.id}>
                {item.grupo !== itensNavegacao[i - 1]?.grupo && (
                  <p className="px-3 pb-1 pt-4 text-[0.6875rem] font-semibold uppercase tracking-wider text-muted">
                    {item.grupo}
                  </p>
                )}
                <Link
                  to={item.rota}
                  onClick={onFechar}
                  aria-current={atual ? 'page' : undefined}
                  className={`${linha} border-l-2 font-medium transition ${
                    atual
                      ? 'border-primary bg-canvas-elevated font-semibold text-ink'
                      : `border-transparent hover:translate-x-[3px] hover:bg-hover hover:text-ink ${bloqueado ? 'text-muted' : 'text-ink-soft'}`
                  }`}
                >
                  <Icone className={`h-4 w-4 shrink-0 ${atual ? 'text-primary' : ''}`} aria-hidden="true" />
                  <span className="flex-1">{item.rotulo}</span>
                  {bloqueado && (
                    <>
                      <Lock className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span className="sr-only">(disponível depois de analisar seu perfil)</span>
                    </>
                  )}
                </Link>
              </div>
            )
          })}
        </nav>
      </div>

      <div className="border-t border-line-soft p-3">
        <Link
          to="/perfil"
          onClick={onFechar}
          className="mb-2 flex items-center gap-3 rounded-xl border border-line-soft p-2.5 hover:bg-canvas-elevated"
        >
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-primary-soft text-xs font-bold text-primary-bright" aria-hidden="true">
            {iniciais}
          </span>
          <span className="min-w-0">
            <span className="block truncate text-sm font-semibold">{nome || 'Seu perfil'}</span>
            <span className="block truncate text-xs text-muted">{objetivo}</span>
          </span>
        </Link>
        <button
          type="button"
          onClick={() => {
            onFechar()
            reiniciar()
          }}
          className={`${linha} cursor-pointer text-ink-soft hover:bg-canvas-elevated hover:text-ink`}
        >
          <RotateCcw className="h-4 w-4 shrink-0" aria-hidden="true" />
          Nova análise
        </button>
      </div>
    </aside>
  )
}
