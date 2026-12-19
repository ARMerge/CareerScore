import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { ContaPage } from './ContaPage'

const renderizar = (modo: 'entrar' | 'criar') =>
  renderToStaticMarkup(
    <MemoryRouter>
      <ContaPage modo={modo} onContinuar={() => {}} />
    </MemoryRouter>,
  )

describe('ContaPage', () => {
  it('não finge autenticar: sem formulário, envio desabilitado e motivo escrito', () => {
    for (const modo of ['entrar', 'criar'] as const) {
      const html = renderizar(modo)
      expect(html).not.toContain('<form')
      expect(html).toContain('Em breve')
      expect(html).toContain('As contas ainda não estão disponíveis. Nada do que você digitar aqui é enviado ou guardado.')
      expect(html).toMatch(/<button[^>]*disabled=""[^>]*aria-describedby="motivo-conta"/)
      expect(html).toContain('Continuar sem conta')
    }
  })

  it('criar conta pede nome e leva a entrar', () => {
    const html = renderizar('criar')
    expect(html).toContain('Nome')
    expect(html).toContain('href="/entrar"')
  })

  it('entrar não pede nome e leva a criar conta', () => {
    const html = renderizar('entrar')
    expect(html).not.toContain('>Nome<')
    expect(html).toContain('href="/criar-conta"')
  })
})
