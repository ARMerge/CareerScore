// @vitest-environment happy-dom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { MemoryRouter, useLocation, useNavigate, type NavigateFunction } from 'react-router'
import { Rotas } from './routes'
import { AnaliseProvider } from './hooks/AnaliseProvider'
import { PerfilProvider } from './hooks/PerfilProvider'
import { useAnalise, type Analise } from './hooks/useAnalise'
import { contextoExternoService } from './services/contextoExternoService'
import { documentTextService } from './services/documentTextService'
import { historyService } from './services/historyService'
import { vagaRecomendacaoService } from './services/vagaRecomendacaoService'
import { criarCandidatoBase } from './test/fixtures'

type Vagas = Awaited<ReturnType<typeof vagaRecomendacaoService.gerarRecomendacoes>>

let analise: Analise
let navegar: NavigateFunction
let rota = ''
let raiz: Root
let responderVagas: (vagas: Vagas) => void

// O Node 25 tem um localStorage global próprio, sem arquivo, que encobre o do happy-dom.
function memoria(): Storage {
  const dados = new Map<string, string>()
  return {
    get length() {
      return dados.size
    },
    key: (i) => [...dados.keys()][i] ?? null,
    getItem: (chave) => dados.get(chave) ?? null,
    setItem: (chave, valor) => void dados.set(chave, String(valor)),
    removeItem: (chave) => void dados.delete(chave),
    clear: () => dados.clear(),
  }
}

function Sonda() {
  analise = useAnalise()
  navegar = useNavigate()
  rota = useLocation().pathname
  return null
}

/** Inicia uma análise e para com a busca de vagas ainda sem resposta. */
async function analisarAteABuscaDeVagas() {
  await act(async () => analise.concluirFormulario(criarCandidatoBase()))
  expect(rota).toBe('/processando')
  await act(() => vi.advanceTimersByTimeAsync(5000))
  expect(vagaRecomendacaoService.gerarRecomendacoes).toHaveBeenCalledOnce()
}

const chegarVagas = () =>
  act(async () => {
    responderVagas({ recomendacoes: [] } as unknown as Vagas)
    await vi.advanceTimersByTimeAsync(100)
  })

describe('sair do processamento', () => {
  beforeEach(async () => {
    vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true)
    vi.useFakeTimers()
    vi.stubGlobal('localStorage', memoria())
    vi.spyOn(contextoExternoService, 'coletar').mockResolvedValue({})
    vi.spyOn(documentTextService, 'extrairTextoCurriculo').mockResolvedValue({ texto: null })
    vi.spyOn(vagaRecomendacaoService, 'gerarRecomendacoes').mockReturnValue(
      new Promise((resolve) => (responderVagas = resolve)),
    )
    vi.spyOn(historyService, 'salvarResultado')
    raiz = createRoot(document.createElement('div'))
    await act(async () =>
      raiz.render(
        <MemoryRouter initialEntries={['/inicio']}>
          <PerfilProvider>
            <AnaliseProvider>
              <Rotas />
              <Sonda />
            </AnaliseProvider>
          </PerfilProvider>
        </MemoryRouter>,
      ),
    )
  })

  afterEach(async () => {
    await act(async () => raiz.unmount())
    vi.useRealTimers()
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('aplica e salva o resultado de quem espera na tela', async () => {
    await analisarAteABuscaDeVagas()
    await chegarVagas()

    expect(analise.resultado).not.toBeNull()
    expect(historyService.salvarResultado).toHaveBeenCalledOnce()
    expect(rota).toBe('/analise')
  })

  it('descarta o resultado que chega depois da saída', async () => {
    await analisarAteABuscaDeVagas()
    await act(async () => navegar('/inicio'))
    await chegarVagas()

    expect(analise.resultado).toBeNull()
    expect(historyService.salvarResultado).not.toHaveBeenCalled()
    expect(rota).toBe('/inicio')
  })
})
