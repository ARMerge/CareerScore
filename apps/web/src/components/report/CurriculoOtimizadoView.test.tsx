import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { CurriculoOtimizadoView } from './CurriculoOtimizadoView'
import type { CurriculoOtimizadoResult } from '../../types/engine'

const vazio = {
  contato: { nome: 'Marina Costa' },
  resumoProfissional: '',
  habilidadesTecnicas: [],
  projetos: [],
  experiencias: [],
  formacao: [],
  certificados: [],
  idiomas: [],
  links: [],
} as unknown as CurriculoOtimizadoResult

const secoes = (curriculo: CurriculoOtimizadoResult) =>
  renderToStaticMarkup(<CurriculoOtimizadoView curriculo={curriculo} />).match(/<section.*?<\/section>/g) ?? []

describe('CurriculoOtimizadoView na impressão', () => {
  it('não imprime as seções que só têm o aviso de vazio', () => {
    const lista = secoes(vazio)
    expect(lista).toHaveLength(4)
    for (const secao of lista) expect(secao).toContain('print:hidden')
  })

  it('imprime as seções preenchidas', () => {
    const [habilidades] = secoes({ ...vazio, habilidadesTecnicas: ['Excel'] })
    expect(habilidades).not.toContain('print:hidden')
  })
})
