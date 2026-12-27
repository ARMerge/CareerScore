import { createContext, useContext } from 'react'
import type { UseCandidatoFormReturn } from './useCandidatoForm'

export const PerfilContext = createContext<UseCandidatoFormReturn | null>(null)

export function usePerfil(): UseCandidatoFormReturn {
  const perfil = useContext(PerfilContext)
  if (!perfil) throw new Error('usePerfil precisa estar dentro de PerfilProvider')
  return perfil
}
