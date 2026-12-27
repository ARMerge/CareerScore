import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { LandingPage } from './LandingPage'

const nada = () => {}

function renderizar(temPerfil: boolean, temAnalise: boolean) {
  return renderToStaticMarkup(
    <LandingPage temPerfil={temPerfil} temAnalise={temAnalise} onPerfil={nada} onAnalise={nada} onNovaAnalise={nada} />,
  )
}

describe('LandingPage', () => {
  it('convida quem chega pela primeira vez', () => {
    const html = renderizar(false, false)
    expect(html).toContain('Descubra o que falta para a vaga que você quer.')
    expect(html).toContain('Começar análise')
    expect(html).toContain('Ver como funciona')
    expect(html).toContain('Exemplo de análise')
    expect(html).not.toContain('Nova análise')
  })

  it('chama de volta quem já começou o perfil', () => {
    expect(renderizar(true, false)).toContain('Continuar meu perfil')
  })

  it('leva à análise quem já tem uma', () => {
    const html = renderizar(true, true)
    expect(html).toContain('Voltar à minha análise')
    expect(html).toContain('Nova análise')
  })
})
