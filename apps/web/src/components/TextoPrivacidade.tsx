import { textoPrivacidade } from '../data/privacidade'

export function TextoPrivacidade() {
  return (
    <>
      {textoPrivacidade.map(({ titulo, texto }) => (
        <p key={titulo}>
          <strong className="font-semibold text-ink">{titulo}.</strong> {texto}
        </p>
      ))}
    </>
  )
}
