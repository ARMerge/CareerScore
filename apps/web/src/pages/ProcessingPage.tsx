import { useEffect, useState } from 'react'
import { Card } from '../components/ui/Card'

interface ProcessingPageProps {
  onFinalizado: () => void
}

const etapasProcessamento = [
  'Lendo dados do perfil...',
  'Lendo o conteúdo do currículo para a checagem de ATS...',
  'Consultando seu GitHub e lendo certificados...',
  'Calculando score de empregabilidade...',
  'Comparando com vagas monitoradas...',
  'Montando plano de ação...',
]

export function ProcessingPage({ onFinalizado }: ProcessingPageProps) {
  const [etapaAtual, setEtapaAtual] = useState(0)

  useEffect(() => {
    const intervalo = setInterval(() => {
      setEtapaAtual((atual) => Math.min(atual + 1, etapasProcessamento.length - 1))
    }, 550)
    const timeout = setTimeout(() => onFinalizado(), 550 * etapasProcessamento.length + 400)
    return () => {
      clearInterval(intervalo)
      clearTimeout(timeout)
    }
  }, [onFinalizado])

  return (
    <Card>
      <h2 className="font-display text-lg font-bold">Analisando seu perfil</h2>
      <p className="mb-4 mt-1 text-sm text-ink-soft">Isso leva poucos segundos.</p>
      <ol className="space-y-3">
        {etapasProcessamento.map((etapa, i) => {
          const feita = i < etapaAtual
          const atual = i === etapaAtual
          return (
            <li
              key={etapa}
              aria-current={atual ? 'step' : undefined}
              className={`flex items-center gap-3 text-sm ${i > etapaAtual ? 'text-muted' : ''}`}
            >
              {/* A etapa atual pulsa só enquanto a análise roda. */}
              <span
                aria-hidden="true"
                className={`w-5 shrink-0 text-center ${feita ? 'animate-pop text-score-high' : atual ? 'animate-pulse' : ''}`}
              >
                {feita ? '✓' : atual ? '●' : ''}
              </span>
              {etapa}
              {feita && <span className="sr-only">(concluída)</span>}
            </li>
          )
        })}
      </ol>
      <p role="status" className="sr-only">
        {etapasProcessamento[etapaAtual]}
      </p>
    </Card>
  )
}
