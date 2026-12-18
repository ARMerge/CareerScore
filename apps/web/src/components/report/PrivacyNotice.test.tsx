import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { PrivacyNotice } from './PrivacyNotice'
import { DialogoPrivacidade } from '../DialogoPrivacidade'
import { resumoPrivacidade, textoPrivacidade } from '../../data/privacidade'

describe('PrivacyNotice', () => {
  it('mostra só o resumo, com o caminho para os detalhes, e fica fora da impressão', () => {
    const html = renderToStaticMarkup(<PrivacyNotice />)
    expect(html).toContain(resumoPrivacidade)
    expect(html).toContain('Ver detalhes')
    expect(html).toContain('print:hidden')
    expect(html).not.toContain(textoPrivacidade[1].texto)
    expect(html).not.toContain('Nada é enviado')
  })

  it('o diálogo traz o texto completo', () => {
    const html = renderToStaticMarkup(<DialogoPrivacidade aberto onFechar={() => {}} />)
    for (const { titulo, texto } of textoPrivacidade) {
      expect(html).toContain(titulo)
      expect(html).toContain(texto)
    }
  })
})
