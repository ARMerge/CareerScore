import { useState } from 'react'

const chave = (idAnalise: string) => `careerscore:plano:${idAnalise}`

function carregar(idAnalise: string): Record<string, boolean> {
  if (typeof window === 'undefined') return {}
  try {
    const bruto = window.localStorage.getItem(chave(idAnalise))
    return bruto ? JSON.parse(bruto) : {}
  } catch {
    return {}
  }
}

/** Tarefas do plano marcadas como concluídas, guardadas neste navegador. */
export function usePlanoConcluidas(idAnalise: string) {
  const [concluidas, setConcluidas] = useState<Record<string, boolean>>(() => carregar(idAnalise))

  function alternar(idPlano: string) {
    setConcluidas((atuais) => {
      const proximas = { ...atuais, [idPlano]: !atuais[idPlano] }
      try {
        window.localStorage.setItem(chave(idAnalise), JSON.stringify(proximas))
      } catch {
        // armazenamento indisponível: a marcação vale só nesta visita
      }
      return proximas
    })
  }

  return { concluidas, alternar }
}
