// @vitest-environment happy-dom
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

async function abrir(rota: string, visiveis: boolean) {
  vi.resetModules()
  vi.doMock('./config/contas', () => ({ CONTAS_VISIVEIS: visiveis }))
  const { Rotas } = await import('./routes')
  const { PerfilProvider } = await import('./hooks/PerfilProvider')
  const { AnaliseProvider } = await import('./hooks/AnaliseProvider')
  const raiz = document.createElement('div')
  const root = createRoot(raiz)
  await act(async () =>
    root.render(
      <MemoryRouter initialEntries={[rota]}>
        <PerfilProvider>
          <AnaliseProvider>
            <Rotas />
          </AnaliseProvider>
        </PerfilProvider>
      </MemoryRouter>,
    ),
  )
  const texto = raiz.innerHTML
  await act(async () => root.unmount())
  return texto
}

describe('telas de conta atrás da flag', () => {
  afterEach(() => vi.doUnmock('./config/contas'))

  it('ligada: botões na página inicial e rotas respondem', async () => {
    vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {}, removeItem: () => {} })
    const inicial = await abrir('/', true)
    expect(inicial).toContain('href="/entrar"')
    expect(inicial).toContain('href="/criar-conta"')
    expect(await abrir('/criar-conta', true)).toContain('Continuar sem conta')
    expect(await abrir('/entrar', true)).toContain('Continuar sem conta')
  })

  it('desligada: nem botões nem rotas', async () => {
    vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {}, removeItem: () => {} })
    for (const rota of ['/', '/entrar', '/criar-conta']) {
      const html = await abrir(rota, false)
      expect(html).toContain('Descubra o que falta')
      expect(html).not.toContain('href="/entrar"')
      expect(html).not.toContain('Continuar sem conta')
    }
  })
})
