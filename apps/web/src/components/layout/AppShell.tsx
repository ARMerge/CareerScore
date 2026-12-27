import { useEffect, useRef, useState } from 'react'
import { Link, Outlet, useLocation } from 'react-router'
import { itensNavegacao } from '../../config/navegacao'
import { useAnalise } from '../../hooks/useAnalise'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'

export function AppShell() {
  const { pathname } = useLocation()
  const { resultado } = useAnalise()
  const [menuAberto, setMenuAberto] = useState(false)
  const botaoMenuRef = useRef<HTMLButtonElement>(null)
  const item = itensNavegacao.find((i) => pathname === i.rota || pathname.startsWith(`${i.rota}/`))
  // O processamento tem cabeçalho próprio, mas não é um item do menu.
  const cabecalho = pathname === '/processando' ? { grupo: 'Seu perfil', rotulo: 'Analisando seu perfil' } : item

  useEffect(() => {
    setMenuAberto(false)
  }, [pathname])

  // Trocar de aba dentro de uma tela não volta ao topo.
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [item?.rota])

  useEffect(() => {
    if (!menuAberto) return
    function aoTeclar(e: KeyboardEvent) {
      if (e.key !== 'Escape') return
      setMenuAberto(false)
      botaoMenuRef.current?.focus()
    }
    window.addEventListener('keydown', aoTeclar)
    // Ao alargar a janela o menu vira coluna fixa; não há mais o que prender.
    const largo = window.matchMedia('(min-width: 1024px)')
    const aoAlargar = () => largo.matches && setMenuAberto(false)
    largo.addEventListener('change', aoAlargar)
    return () => {
      window.removeEventListener('keydown', aoTeclar)
      largo.removeEventListener('change', aoAlargar)
    }
  }, [menuAberto])

  function fecharMenu() {
    if (!menuAberto) return
    setMenuAberto(false)
    botaoMenuRef.current?.focus()
  }

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink lg:flex-row">
      <Topbar
        pontuacao={resultado?.analise.scoreEmpregabilidade ?? null}
        menuAberto={menuAberto}
        onAbrirMenu={() => setMenuAberto(true)}
        botaoMenuRef={botaoMenuRef}
      />
      {menuAberto && <div className="fixed inset-0 z-40 bg-black/60 lg:hidden" onClick={fecharMenu} aria-hidden="true" />}
      <Sidebar aberto={menuAberto} onFechar={fecharMenu} />

      <div className="flex min-w-0 flex-1 flex-col">
        {cabecalho && (
          <header className="border-b border-line-soft px-4 py-5 sm:px-6 print:hidden">
            <div className="mx-auto max-w-5xl">
              <p className="text-xs text-muted">{cabecalho.grupo}</p>
              <h1 className="font-display mt-1 text-2xl font-bold sm:text-3xl">{cabecalho.rotulo}</h1>
            </div>
          </header>
        )}
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 sm:px-6">
          <Outlet />
          {item?.proximo && resultado && (
            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-line-soft pt-5 print:hidden">
              <p className="text-sm text-ink-soft">{item.proximo.texto}</p>
              <Link
                to={item.proximo.rota}
                className="inline-flex min-h-10 items-center rounded-lg bg-primary-strong px-4 py-2 text-sm font-semibold text-white transition duration-150 hover:-translate-y-px active:translate-y-0 active:scale-[0.97] hover:bg-primary-strong-hover"
              >
                {item.proximo.rotulo} →
              </Link>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}
