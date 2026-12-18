/** Cor de alerta de uma nota de 0 a 100: verde a partir de 75, amarelo a partir de 50, vermelho abaixo. */
export function tomDaNota(nota: number): 'high' | 'mid' | 'low' {
  if (nota >= 75) return 'high'
  return nota >= 50 ? 'mid' : 'low'
}
