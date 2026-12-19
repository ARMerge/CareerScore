import { useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

/**
 * Número que sobe de 0 até o valor, para acompanhar o desenho de um anel.
 * Mude `repeticao` para contar de novo. Com movimento reduzido, mostra o valor direto.
 */
export function useContagem(alvo: number, repeticao = 0, duracaoMs = 1200): number {
  const [valor, setValor] = useState(alvo)

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setValor(alvo)
      return
    }
    let quadro = 0
    const inicio = performance.now()
    function passo(agora: number) {
      const t = Math.min(1, Math.max(0, (agora - inicio) / duracaoMs))
      setValor(Math.round(alvo * (1 - (1 - t) ** 3)))
      if (t < 1) quadro = requestAnimationFrame(passo)
    }
    // A impressão fotografa a tela na hora: sem isto, o PDF sairia com um número
    // intermediário.
    function concluir() {
      cancelAnimationFrame(quadro)
      flushSync(() => setValor(alvo))
    }
    setValor(0)
    quadro = requestAnimationFrame(passo)
    window.addEventListener('beforeprint', concluir)
    return () => {
      cancelAnimationFrame(quadro)
      window.removeEventListener('beforeprint', concluir)
    }
  }, [alvo, repeticao, duracaoMs])

  return valor
}
