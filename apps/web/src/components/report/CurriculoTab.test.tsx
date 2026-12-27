import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { CurriculoTab } from './CurriculoTab'
import { analysisService } from '../../services/analysisService'
import { careerAnalysisEngine } from '../../services/engine/careerAnalysisEngine'
import { criarCandidatoBase } from '../../test/fixtures'

describe('CurriculoTab na impressão só do currículo', () => {
  it('não deixa nenhum bloco em volta do currículo ser escondido', async () => {
    const candidato = criarCandidatoBase({ nome: 'Marina Costa' })
    const curriculoOtimizado = await careerAnalysisEngine.gerarCurriculoOtimizado({ candidato, contextoExterno: {} })
    const html = renderToStaticMarkup(
      <CurriculoTab
        resultado={{ candidato, analise: analysisService.gerarAnalise(candidato), recomendacoes: [], curriculoOtimizado }}
        ativa
      />,
    )

    // O index.css esconde, nesse modo, todo .print-reveal sem .curriculo-tab.
    const blocos = [...html.matchAll(/class="([^"]*\bprint-reveal\b[^"]*)"/g)].map((m) => m[1])
    expect(blocos.length).toBeGreaterThan(1)
    for (const classes of blocos) expect(classes).toContain('curriculo-tab')
  })
})
