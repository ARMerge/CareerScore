import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { AtsCompatibilityCard } from './AtsCompatibilityCard'
import type { AtsAnalysisResult } from '../../types/engine'

function render(justificativas: string[]) {
  const categorias = justificativas.map((justificativa, i) => ({
    chave: `c${i}`,
    nome: `Categoria ${i}`,
    nota: 5,
    justificativa,
    recomendacoes: [],
  })) as unknown as AtsAnalysisResult['categorias']
  const resultado = { notaGeral: 50, resumo: 'Resumo.', baseadoEmTexto: true, categorias } as AtsAnalysisResult
  return renderToStaticMarkup(<AtsCompatibilityCard resultado={resultado} />)
}

const vezes = (html: string, texto: string) => html.split(texto).length - 1

describe('AtsCompatibilityCard', () => {
  it('mostra uma única vez a explicação igual em todas as categorias', () => {
    const html = render(['Estimada pelo formulário.', 'Estimada pelo formulário.'])
    expect(vezes(html, 'Estimada pelo formulário.')).toBe(1)
    expect(html).toContain('Em todas as categorias:')
  })

  it('agrupa a explicação repetida e mantém a diferente na própria linha', () => {
    const html = render(['Falha na leitura.', 'Estimada.', 'Estimada.'])
    expect(vezes(html, 'Estimada.')).toBe(1)
    expect(vezes(html, 'Falha na leitura.')).toBe(1)
    expect(html).toContain('Em Categoria 1, Categoria 2:')
  })
})
