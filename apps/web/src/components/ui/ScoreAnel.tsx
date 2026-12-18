import { useContagem } from '../../hooks/useContagem'

interface ScoreAnelProps {
  /** 0 a 100. */
  valor: number
  descricao: string
  legenda: string
  sufixo?: string
  /** Mude para desenhar o anel de novo. */
  repeticao?: number
  className?: string
}

const RAIO = 55
const CIRCUNFERENCIA = 2 * Math.PI * RAIO

export function ScoreAnel({ valor, descricao, legenda, sufixo = '', repeticao = 0, className = '' }: ScoreAnelProps) {
  const exibido = useContagem(valor, repeticao)
  const arco = (Math.min(100, Math.max(0, valor)) / 100) * CIRCUNFERENCIA

  return (
    <svg viewBox="0 0 120 120" role="img" aria-label={descricao} className={className}>
      <circle cx="60" cy="60" r={RAIO} fill="none" stroke="var(--color-line-soft)" strokeWidth="7" />
      <circle
        key={repeticao}
        cx="60"
        cy="60"
        r={RAIO}
        fill="none"
        stroke="var(--color-primary)"
        strokeWidth="7"
        strokeLinecap="round"
        strokeDasharray={`${arco} ${CIRCUNFERENCIA}`}
        transform="rotate(-90 60 60)"
        className="animate-draw"
        style={{ '--arco': arco } as React.CSSProperties}
      />
      <text x="60" y="62" textAnchor="middle" fontSize="36" fontWeight="600" fill="var(--color-ink)">
        {exibido}
        {sufixo}
      </text>
      <text x="60" y="88" textAnchor="middle" fontSize="13" fill="var(--color-muted)" className="font-mono">
        {legenda}
      </text>
    </svg>
  )
}
