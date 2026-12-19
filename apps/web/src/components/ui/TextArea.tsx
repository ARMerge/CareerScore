import { useId, type TextareaHTMLAttributes } from 'react'

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string
  error?: string
}

export function TextArea({ label, error, id, className = '', ...props }: TextAreaProps) {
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
      <textarea
        id={idCampo}
        aria-describedby={error ? idAjuda : undefined}
        rows={3}
        className={`rounded-lg border bg-canvas px-3 py-2.5 text-sm text-[var(--color-ink)]
          placeholder:text-[var(--color-muted)] transition-colors resize-none
          focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary-soft)]
          ${error ? 'border-[var(--color-score-low)]' : 'border-field'} ${className}`}
        {...props}
      />
      {error && <span id={idAjuda} role="alert" className="text-xs text-[var(--color-score-low)]">{error}</span>}
    </div>
  )
}
