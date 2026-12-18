import type { HTMLAttributes, ReactNode } from 'react'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode
}

export function Card({ children, className = '', ...props }: CardProps) {
  return (
    <div
      className={`rounded-xl border border-line-soft bg-canvas-raised p-6 transition-colors hover:border-line ${className}`}
      {...props}
    >
      {children}
    </div>
  )
}
