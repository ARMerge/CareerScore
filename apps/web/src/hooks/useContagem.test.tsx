// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { useContagem } from './useContagem'

function Nota() {
  return <p>{useContagem(69)}</p>
}

describe('useContagem', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('mostra o valor final na hora de imprimir, mesmo no meio da animação', async () => {
    vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true)
    vi.stubGlobal('requestAnimationFrame', () => 1) // a animação nunca avança
    vi.stubGlobal('cancelAnimationFrame', () => {})
    const alvo = document.createElement('div')
    const raiz = createRoot(alvo)
    await act(async () => raiz.render(<Nota />))
    expect(alvo.textContent).not.toBe('69')

    await act(async () => void window.dispatchEvent(new Event('beforeprint')))

    expect(alvo.textContent).toBe('69')
    await act(async () => raiz.unmount())
  })
})
