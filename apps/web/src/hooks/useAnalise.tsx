import { createContext, useContext, useRef, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router'
import type { Candidato, ResultadoProcessamento, SugestaoCarreira } from '../types/models'
import type { ContextoExterno } from '../types/externo'
import { analysisService } from '../services/analysisService'
import { vagaRecomendacaoService } from '../services/vagaRecomendacaoService'
import { marketPatternService } from '../services/marketPatternService'
import { historyService, type HistoricoScoreItem } from '../services/historyService'
import { contextoExternoService } from '../services/contextoExternoService'
import { documentTextService, type TextoExtraido } from '../services/documentTextService'
import { careerAnalysisEngine } from '../services/engine/careerAnalysisEngine'
import { gerarSugestoesCarreira, sugestaoParaObjetivo } from '../services/sugestaoCarreiraService'

interface Analise {
  candidato: Candidato | null
  resultado: ResultadoProcessamento | null
  historico: HistoricoScoreItem[]
  concluirFormulario: (candidato: Candidato) => void
  finalizarProcessamento: () => Promise<void>
  atualizarVagas: () => Promise<void>
  reanalisar: () => void
  escolherSugestao: (sugestao: SugestaoCarreira) => void
  reiniciar: () => void
}

const AnaliseContext = createContext<Analise | null>(null)

async function buscarVagas(candidato: Candidato, forcarAtualizacao = false) {
  const { recomendacoes, ...meta } = await vagaRecomendacaoService.gerarRecomendacoes(candidato, { forcarAtualizacao })
  const padraoMercado = marketPatternService.calcularPadraoMercado(candidato, recomendacoes.map((r) => r.vaga))
  const {
    fontesComFalha, codigosErro, usouFallback, deCache, consultadoEm, totalVagasRetornadas,
    totalVagasEncontradas, totalVagasRecentes, totalVagasElegiveis, distribuicaoFaixas, statusFonteReal,
  } = meta
  const metaVagas = {
    fontesComFalha, codigosErro, usouFallback, deCache, consultadoEm, totalVagasRetornadas,
    totalVagasEncontradas, totalVagasRecentes, totalVagasElegiveis, distribuicaoFaixas, statusFonteReal,
  }
  return { recomendacoes, padraoMercado, metaVagas }
}

interface AnaliseProviderProps {
  children: ReactNode
  resultadoInicial?: ResultadoProcessamento | null
}

export function AnaliseProvider({ children, resultadoInicial = null }: AnaliseProviderProps) {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [candidato, setCandidato] = useState<Candidato | null>(null)
  const [resultado, setResultado] = useState<ResultadoProcessamento | null>(resultadoInicial)
  const [historico, setHistorico] = useState<HistoricoScoreItem[]>(() => historyService.listar())
  const contextoExternoRef = useRef<Promise<ContextoExterno> | null>(null)
  const textoCurriculoRef = useRef<Promise<TextoExtraido> | null>(null)
  /** Muda a cada nova análise ou reinício, para descartar resultados que chegam atrasados. */
  const execucaoRef = useRef(0)
  const rotaRef = useRef(pathname)
  rotaRef.current = pathname

  function processar(proximo: Candidato) {
    execucaoRef.current += 1
    setCandidato(proximo)
    // Dispara em paralelo, durante a animação de processamento: análise real de
    // GitHub, leitura de certificados e leitura do currículo (para a análise de ATS).
    contextoExternoRef.current = contextoExternoService.coletar(proximo)
    textoCurriculoRef.current = documentTextService.extrairTextoCurriculo(proximo.curriculo)
    navigate('/processando')
  }

  async function finalizarProcessamento() {
    if (!candidato) return
    const execucao = execucaoRef.current
    const [contexto, textoExtraido] = await Promise.all([
      contextoExternoRef.current ?? Promise.resolve({}),
      textoCurriculoRef.current ?? Promise.resolve({ texto: null } as TextoExtraido),
    ])
    const analise = analysisService.gerarAnalise(candidato, contexto)
    const sugestoesCarreira = candidato.objetivoProfissional.modo === 'exploracao'
      ? gerarSugestoesCarreira(candidato)
      : []
    const vagas = await buscarVagas(candidato)
    const atsAnalise = await careerAnalysisEngine.analisarAts({
      candidato,
      textoCurriculo: textoExtraido.texto,
      motivoTextoIndisponivel: textoExtraido.motivo,
    })
    const curriculoOtimizado = await careerAnalysisEngine.gerarCurriculoOtimizado({
      candidato,
      contextoExterno: contexto,
    })
    if (execucao !== execucaoRef.current) return
    const novoResultado: ResultadoProcessamento = {
      candidato,
      analise,
      contextoExterno: contexto,
      atsAnalise,
      curriculoOtimizado,
      sugestoesCarreira,
      ...vagas,
    }
    setResultado(novoResultado)
    setHistorico(historyService.salvarResultado(novoResultado))
    if (rotaRef.current === '/processando') navigate('/analise', { replace: true })
  }

  /** Busca vagas de novo, ignorando o cache — só disparado pelo clique explícito em "Atualizar vagas". */
  async function atualizarVagas() {
    if (!resultado) return
    const execucao = execucaoRef.current
    const vagas = await buscarVagas(resultado.candidato, true)
    if (execucao !== execucaoRef.current) return
    setResultado({ ...resultado, ...vagas })
  }

  function reanalisar() {
    if (!resultado) return
    const anterior = resultado.candidato
    setResultado(null)
    processar(anterior)
  }

  function escolherSugestao(sugestao: SugestaoCarreira) {
    if (!resultado) return
    const atualizado = sugestaoParaObjetivo(resultado.candidato, sugestao)
    setResultado(null)
    processar(atualizado)
  }

  function reiniciar() {
    execucaoRef.current += 1
    setCandidato(null)
    setResultado(null)
    navigate('/')
  }

  return (
    <AnaliseContext.Provider
      value={{
        candidato,
        resultado,
        historico,
        concluirFormulario: processar,
        finalizarProcessamento,
        atualizarVagas,
        reanalisar,
        escolherSugestao,
        reiniciar,
      }}
    >
      {children}
    </AnaliseContext.Provider>
  )
}

export function useAnalise(): Analise {
  const analise = useContext(AnaliseContext)
  if (!analise) throw new Error('useAnalise precisa estar dentro de AnaliseProvider')
  return analise
}
