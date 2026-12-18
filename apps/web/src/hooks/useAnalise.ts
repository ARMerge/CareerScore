import { createContext, useContext } from 'react'
import type { Candidato, ResultadoProcessamento, SugestaoCarreira } from '../types/models'
import type { HistoricoScoreItem } from '../services/historyService'

export interface Analise {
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

export const AnaliseContext = createContext<Analise | null>(null)

export function useAnalise(): Analise {
  const analise = useContext(AnaliseContext)
  if (!analise) throw new Error('useAnalise precisa estar dentro de AnaliseProvider')
  return analise
}
