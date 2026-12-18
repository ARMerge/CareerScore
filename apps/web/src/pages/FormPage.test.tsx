import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter, Route, Routes } from 'react-router'
import { FormPage } from './FormPage'
import { AnaliseProvider } from '../hooks/AnaliseProvider'
import { PerfilProvider } from '../hooks/PerfilProvider'

function renderizar(rota: string) {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[rota]}>
      <PerfilProvider>
        <AnaliseProvider>
          <Routes>
            <Route path="perfil/:aba?" element={<FormPage onConcluir={() => {}} />} />
          </Routes>
        </AnaliseProvider>
      </PerfilProvider>
    </MemoryRouter>,
  )
}

describe('FormPage', () => {
  it('mostra o que falta e bloqueia a análise sem apontar erros antes da hora', () => {
    const html = renderizar('/perfil')
    expect(html).toContain('Antes de analisar')
    expect(html).toContain('Para analisar, falta: dados pessoais')
    expect(html).toContain('disabled=""')
    expect(html).toContain('Dados pessoais e objetivo')
    expect(html).not.toContain('Informe seu nome completo.')
  })

  it('abre a parte do perfil indicada na rota', () => {
    const html = renderizar('/perfil/links')
    expect(html).toContain('Links e evidências')
    expect(html).not.toContain('Nome completo')
  })
})
