import { useEffect, type RefObject } from 'react'

const FOCAVEIS =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled])'

/**
 * Para janelas sobre a tela (diálogo, menu lateral no celular): leva o foco para
 * dentro, prende o Tab ali e, ao fechar, devolve o foco a quem o tinha.
 */
export function useFocoPreso(ref: RefObject<HTMLElement | null>, ativo: boolean) {
  useEffect(() => {
    const caixa = ref.current
    if (!ativo || !caixa) return
    const anterior = document.activeElement as HTMLElement | null
    const focaveis = () => Array.from(caixa.querySelectorAll<HTMLElement>(FOCAVEIS))
    focaveis()[0]?.focus()

    function aoTeclar(e: KeyboardEvent) {
      if (e.key !== 'Tab') return
      const lista = focaveis()
      const indice = lista.indexOf(document.activeElement as HTMLElement)
      const saindo = indice === -1 || (e.shiftKey ? indice === 0 : indice === lista.length - 1)
      if (!saindo) return
      e.preventDefault()
      lista[e.shiftKey ? lista.length - 1 : 0]?.focus()
    }
    document.addEventListener('keydown', aoTeclar)
    return () => {
      document.removeEventListener('keydown', aoTeclar)
      anterior?.focus()
    }
  }, [ref, ativo])
}
