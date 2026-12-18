import { textoPrivacidade } from '../data/privacidade'
import { ConfirmDialog } from './ui/ConfirmDialog'

/** Diálogo de privacidade, o mesmo na landing e na análise. */
export function DialogoPrivacidade({ aberto, onFechar }: { aberto: boolean; onFechar: () => void }) {
  return (
    <ConfirmDialog
      aberto={aberto}
      titulo="Privacidade"
      mensagem={textoPrivacidade.map(({ titulo, texto }) => (
        <p key={titulo}>
          <strong className="font-semibold text-ink">{titulo}.</strong> {texto}
        </p>
      ))}
      acaoPrimaria={{ rotulo: 'Fechar', onClick: onFechar }}
      onFechar={onFechar}
    />
  )
}
