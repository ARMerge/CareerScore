import { useId, type InputHTMLAttributes } from 'react'

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string
  error?: string
  hint?: string
}

export function Input({ label, error, hint, id, className = '', ...props }: InputProps) {
  const gerado = useId()
  const idCampo = id ?? gerado
  const idAjuda = `${idCampo}-ajuda`
  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={idCampo} className="text-xs font-semibold text-ink-soft">
          {label}
        </label>
      )}
      <input
        id={idCampo}
        aria-describedby={error || hint ? idAjuda : undefined}
        className={`rounded-lg border bg-canvas px-3 py-2.5 text-sm text-[var(--color-ink)]
          placeholder:text-[var(--color-muted)] transition-colors
          focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary-soft)]
          ${error ? 'border-[var(--color-score-low)]' : 'border-field'} ${className}`}
        aria-invalid={!!error}
        {...props}
      />
      {error ? (
        <span id={idAjuda} role="alert" className="text-xs text-[var(--color-score-low)]">{error}</span>
      ) : hint ? (
        <span id={idAjuda} className="text-xs text-[var(--color-muted)]">{hint}</span>
      ) : null}
    </div>
  )
}
