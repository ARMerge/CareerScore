import { Link } from 'react-router'
import { CONTAS_VISIVEIS } from '../../config/contas'
import { Marca } from './Sidebar'

const botaoConta = 'inline-flex h-10 items-center rounded-lg px-2.5 text-sm font-semibold transition duration-150 hover:-translate-y-px active:translate-y-0 active:scale-[0.97] sm:px-4'

function Logo() {
  return (
    <>
      <Marca />
      <span className="font-display text-lg font-bold">CareerScore</span>
    </>
  )
}

/** Cabeçalho das telas sem menu lateral: a inicial e as de conta. */
export function TopoPublico() {
  return (
    <div className="border-b border-line-soft">
      <header className="mx-auto flex h-[68px] max-w-[1180px] items-center justify-between gap-3 px-[1.125rem] sm:px-6">
        {CONTAS_VISIVEIS ? (
          <>
            <Link to="/" className="flex min-h-10 items-center gap-2 sm:gap-2.5">
              <Logo />
            </Link>
            <nav aria-label="Conta" className="flex gap-1 sm:gap-2">
              <Link to="/entrar" className={`${botaoConta} hover:bg-canvas-raised`}>
                Entrar
              </Link>
              <Link to="/criar-conta" className={`${botaoConta} border border-button-line bg-canvas-raised hover:border-button-line-hover`}>
                Criar conta
              </Link>
            </nav>
          </>
        ) : (
          <div className="flex items-center gap-2.5">
            <Logo />
          </div>
        )}
      </header>
    </div>
  )
}
