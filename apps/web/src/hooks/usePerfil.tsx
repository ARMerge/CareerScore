import { createContext, useContext, type ReactNode } from 'react'
import { useCandidatoForm, type UseCandidatoFormReturn } from './useCandidatoForm'

const PerfilContext = createContext<UseCandidatoFormReturn | null>(null)

/** Mantém o perfil em preenchimento (inclusive o arquivo anexado) entre as telas. */
export function PerfilProvider({ children }: { children: ReactNode }) {
  const form = useCandidatoForm()
  return <PerfilContext.Provider value={form}>{children}</PerfilContext.Provider>
}

export function usePerfil(): UseCandidatoFormReturn {
  const perfil = useContext(PerfilContext)
  if (!perfil) throw new Error('usePerfil precisa estar dentro de PerfilProvider')
  return perfil
}
