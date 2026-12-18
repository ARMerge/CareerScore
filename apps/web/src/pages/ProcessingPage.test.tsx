import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { ProcessingPage } from './ProcessingPage'

describe('ProcessingPage', () => {
  it('lista as etapas e marca a primeira como atual', () => {
    const html = renderToStaticMarkup(<ProcessingPage onFinalizado={() => {}} />)
    expect(html).toContain('Isso leva poucos segundos.')
    expect(html.match(/<li/g)).toHaveLength(6)
    expect(html).toMatch(/aria-current="step"[\s\S]*?Lendo dados do perfil/)
    expect(html).not.toContain('✓')
  })
})
