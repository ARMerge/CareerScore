import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { RecursosEstudoList } from './RecursosEstudoList'

describe('RecursosEstudoList', () => {
  it('mostra o nome do site e mantém o destino real no link', () => {
    const url = 'https://www.atlassian.com/agile'
    const html = renderToStaticMarkup(
      <RecursosEstudoList recursos={[{ competencia: 'Gestão de projetos', url, descricao: 'Fundamentos.' }]} />,
    )
    expect(html).toContain(`href="${url}"`)
    expect(html).toContain('>atlassian.com ↗</a>')
  })
})
