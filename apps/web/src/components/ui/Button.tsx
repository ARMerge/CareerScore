import type { ButtonHTMLAttributes, ReactNode } from 'react'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost'
  children: ReactNode
}

const estilos: Record<string, string> = {
  primary:
    'bg-primary-strong text-white font-semibold enabled:hover:bg-primary-strong-hover enabled:hover:-translate-y-px',
  secondary:
    'border border-button-line text-ink enabled:hover:border-button-line-hover enabled:hover:bg-canvas-elevated enabled:hover:-translate-y-px',
  ghost:
    'text-ink-soft enabled:hover:bg-canvas-elevated enabled:hover:text-ink',
}

export function Button({ variant = 'primary', className = '', children, ...props }: ButtonProps) {
  return (
    <button
      className={`inline-flex min-h-10 cursor-pointer items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm
        font-medium transition duration-150 enabled:active:translate-y-0 enabled:active:scale-[0.97]
        disabled:cursor-not-allowed disabled:opacity-45 ${estilos[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}
