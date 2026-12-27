import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { InicioPage } from './InicioPage'
import { AnaliseProvider } from '../hooks/AnaliseProvider'
import { PerfilProvider } from '../hooks/PerfilProvider'
import { analysisService } from '../services/analysisService'
import { criarCandidatoBase } from '../test/fixtures'
import type { ResultadoProcessamento } from '../types/models'

function renderizar(resultado: ResultadoProcessamento | null) {
  return renderToStaticMarkup(
    <MemoryRouter>
      <PerfilProvider>
        <AnaliseProvider resultadoInicial={resultado}>
          <InicioPage />
        </AnaliseProvider>
      </PerfilProvider>
    </MemoryRouter>,
  )
}

describe('InicioPage', () => {
  it('sem análise, mostra os três passos e pede o perfil', () => {
    const html = renderizar(null)
    expect(html).toContain('Itens obrigatórios pendentes')
    expect(html).toContain('Complete seu perfil primeiro')
    expect(html).not.toContain('Vagas que mais combinam')
  })

  it('com análise, mostra a nota, o próximo passo e as vagas', () => {
    const candidato = criarCandidatoBase()
    const analise = analysisService.gerarAnalise(candidato)
    const html = renderizar({ candidato, analise, recomendacoes: [] })
    expect(html).toContain(`Score ${analise.scoreEmpregabilidade} de 100`)
    expect(html).toContain('Seu próximo passo')
    expect(html).toContain('Nenhuma vaga disponível')
  })
})
