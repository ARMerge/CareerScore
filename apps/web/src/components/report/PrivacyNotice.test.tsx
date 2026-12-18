import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { PrivacyNotice } from './PrivacyNotice'
import { textoPrivacidade } from '../../data/privacidade'

describe('PrivacyNotice', () => {
  it('mostra o mesmo texto do diálogo de privacidade', () => {
    const html = renderToStaticMarkup(<PrivacyNotice />)
    for (const { titulo, texto } of textoPrivacidade) {
      expect(html).toContain(titulo)
      expect(html).toContain(texto)
    }
    expect(html).not.toContain('Nada é enviado')
  })
})
