import { useId, type SelectHTMLAttributes } from 'react'

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string
  error?: string
  options: { value: string; label: string }[]
  placeholder?: string
}

export function Select({ label, error, options, placeholder, id, className = '', ...props }: SelectProps) {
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
      <select
        id={idCampo}
        aria-describedby={error ? idAjuda : undefined}
        className={`rounded-lg border bg-canvas px-3 py-2.5 text-sm text-[var(--color-ink)]
          transition-colors focus:border-[var(--color-primary)] focus:ring-2
          focus:ring-[var(--color-primary-soft)]
          ${error ? 'border-[var(--color-score-low)]' : 'border-field'} ${className}`}
        aria-invalid={!!error}
        {...props}
      >
        {placeholder && (
          <option value="" disabled hidden>
            {placeholder}
          </option>
        )}
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {error && <span id={idAjuda} role="alert" className="text-xs text-[var(--color-score-low)]">{error}</span>}
    </div>
  )
}
