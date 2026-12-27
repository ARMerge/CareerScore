import type { ReactNode } from 'react'

interface BadgeProps {
  children: ReactNode
  tone?: 'neutral' | 'primary' | 'high' | 'mid' | 'low'
}

const tons: Record<string, string> = {
  neutral: 'bg-[var(--color-canvas-elevated)] text-[var(--color-ink-soft)]',
  primary: 'bg-[var(--color-primary-soft)] text-[var(--color-primary-bright)]',
  high: 'bg-[var(--color-score-high-soft)] text-[var(--color-score-high)]',
  mid: 'bg-[var(--color-score-mid-soft)] text-[var(--color-score-mid)]',
  low: 'bg-[var(--color-score-low-soft)] text-[var(--color-score-low)]',
}

export function Badge({ children, tone = 'neutral' }: BadgeProps) {
  return (
    <span className={`inline-flex items-center rounded px-2.5 py-1 text-xs font-semibold leading-tight ${tons[tone]}`}>
      {children}
    </span>
  )
}
