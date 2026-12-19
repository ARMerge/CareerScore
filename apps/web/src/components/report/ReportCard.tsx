import type { ReactNode } from 'react'
import { Card } from '../ui/Card'

interface ReportCardProps {
  title: string
  children: ReactNode
  className?: string
}

/** Card padrão usado em todas as seções do relatório (Perfil/Vagas/Plano). */
export function ReportCard({ title, children, className = '' }: ReportCardProps) {
  return (
    <Card className={`rounded-xl p-5 print:p-4 ${className}`}>
      <h2 className="mb-4 font-display text-lg font-bold text-[var(--color-ink)]">{title}</h2>
      {children}
    </Card>
  )
}
