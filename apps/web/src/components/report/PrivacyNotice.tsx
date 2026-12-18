import { TextoPrivacidade } from '../TextoPrivacidade'

export function PrivacyNotice() {
  return (
    <div className="rounded-lg border border-[var(--color-primary)] bg-[var(--color-primary-soft)] px-4 py-3">
      <p className="text-sm font-medium text-[var(--color-primary-bright)]">Privacidade</p>
      <div className="mt-2 space-y-2 text-sm text-[var(--color-ink-soft)]">
        <TextoPrivacidade />
      </div>
    </div>
  )
}
