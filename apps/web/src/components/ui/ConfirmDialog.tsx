import { useEffect, useRef, type ReactNode } from 'react'
import { useFocoPreso } from '../../hooks/useFocoPreso'
import { Button } from './Button'

interface AcaoDialogo {
  rotulo: string
  onClick: () => void
}

interface ConfirmDialogProps {
  aberto: boolean
  titulo: string
  mensagem: ReactNode
  /** Ação em destaque (ex: "Exportar mesmo assim"). */
  acaoPrimaria: AcaoDialogo
  /** Ação alternativa, mais segura (ex: "Revisar pendências"). Omitida em avisos. */
  acaoSecundaria?: AcaoDialogo
  /** Fechar sem escolher nenhuma ação (clique fora ou Esc). */
  onFechar: () => void
}

/**
 * Diálogo de confirmação genérico com dois rótulos customizados — diferente
 * de window.confirm(), que só oferece "OK/Cancelar" fixos pelo navegador.
 */
export function ConfirmDialog({ aberto, titulo, mensagem, acaoPrimaria, acaoSecundaria, onFechar }: ConfirmDialogProps) {
  const caixaRef = useRef<HTMLDivElement>(null)
  useFocoPreso(caixaRef, aberto)

  useEffect(() => {
    if (!aberto) return
    function aoTeclar(e: KeyboardEvent) {
      if (e.key === 'Escape') onFechar()
    }
    window.addEventListener('keydown', aoTeclar)
    return () => window.removeEventListener('keydown', aoTeclar)
  }, [aberto, onFechar])

  if (!aberto) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center animate-fade bg-black/75 p-4 print:hidden"
      onClick={onFechar}
    >
      <div
        ref={caixaRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="confirm-dialog-titulo"
        className="max-h-[90dvh] w-full max-w-md overflow-y-auto animate-pop rounded-xl border border-line bg-canvas-raised p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="confirm-dialog-titulo" className="mb-2 font-display text-base font-semibold text-[var(--color-ink)]">
          {titulo}
        </h2>
        <div className="mb-5 space-y-3 text-sm leading-relaxed text-[var(--color-ink-soft)]">{mensagem}</div>
        <div className="flex flex-wrap justify-end gap-2">
          {acaoSecundaria && (
            <Button variant="secondary" onClick={acaoSecundaria.onClick}>
              {acaoSecundaria.rotulo}
            </Button>
          )}
          <Button variant="primary" onClick={acaoPrimaria.onClick}>
            {acaoPrimaria.rotulo}
          </Button>
        </div>
      </div>
    </div>
  )
}
