import { useState } from 'react'
import { resumoPrivacidade } from '../../data/privacidade'
import { DialogoPrivacidade } from '../DialogoPrivacidade'

/** Fica fora do PDF: é uma informação sobre o site, não sobre o relatório. */
export function PrivacyNotice() {
  const [aberto, setAberto] = useState(false)
  return (
    <div className="mt-6 border-t border-line-soft pt-4 print:hidden">
      <p className="text-xs font-semibold text-ink-soft">Privacidade</p>
      <p className="mt-1 text-xs text-muted">
        {resumoPrivacidade}{' '}
        <button type="button" onClick={() => setAberto(true)} className="cursor-pointer text-primary-bright underline">
          Ver detalhes
        </button>
      </p>
      <DialogoPrivacidade aberto={aberto} onFechar={() => setAberto(false)} />
    </div>
  )
}
