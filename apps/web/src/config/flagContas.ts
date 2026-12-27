/**
 * Decide se as telas "Entrar" e "Criar conta" existem neste build.
 * Só `VITE_ENABLE_ACCOUNT_UI=true` liga; o deploy de produção nunca liga.
 */
export function contasVisiveis(flag: string | undefined, ambienteVercel: string | undefined): boolean {
  return flag === 'true' && ambienteVercel !== 'production'
}
