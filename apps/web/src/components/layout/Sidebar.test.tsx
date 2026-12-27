import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { Sidebar } from './Sidebar'
import { itensNavegacao } from '../../config/navegacao'
import { AnaliseProvider } from '../../hooks/AnaliseProvider'
import { PerfilProvider } from '../../hooks/PerfilProvider'
import { criarCandidatoBase } from '../../test/fixtures'
import { analysisService } from '../../services/analysisService'
import type { ResultadoProcessamento } from '../../types/models'

function renderizar(resultado: ResultadoProcessamento | null, rota = '/perfil') {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[rota]}>
      <PerfilProvider>
        <AnaliseProvider resultadoInicial={resultado}>
          <Sidebar aberto={false} onFechar={() => {}} />
        </AnaliseProvider>
      </PerfilProvider>
    </MemoryRouter>,
  )
}

describe('Sidebar', () => {
  it.each(['/perfil/links', '/processando'])('mantém Meu perfil marcado em %s', (rota) => {
    expect(renderizar(null, rota)).toMatch(/aria-current="page"[^>]*href="\/perfil"/)
  })

  it('mostra todos os itens do registro e marca o atual', () => {
    const html = renderizar(null)
    for (const item of itensNavegacao) expect(html).toContain(item.rotulo)
    expect(html).toMatch(/aria-current="page"[^>]*href="\/perfil"/)
  })

  it('marca como bloqueadas as telas que dependem de uma análise', () => {
    expect(renderizar(null).match(/disponível depois de analisar/g)).toHaveLength(4)
  })

  it('libera as telas depois da análise', () => {
    const candidato = criarCandidatoBase()
    const html = renderizar({ candidato, analise: analysisService.gerarAnalise(candidato), recomendacoes: [] })
    expect(html).not.toContain('disponível depois de analisar')
  })
})
