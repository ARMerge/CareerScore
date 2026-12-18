import type { ReactNode } from 'react'
import { useCandidatoForm } from './useCandidatoForm'
import { PerfilContext } from './usePerfil'

/** Mantém o perfil em preenchimento (inclusive o arquivo anexado) entre as telas. */
export function PerfilProvider({ children }: { children: ReactNode }) {
  const form = useCandidatoForm()
  return <PerfilContext.Provider value={form}>{children}</PerfilContext.Provider>
}
