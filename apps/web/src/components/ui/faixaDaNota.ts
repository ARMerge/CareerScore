/**
 * Palavra da faixa de uma nota e a cor dela. Os limites são os mesmos do resumo
 * profissional (analysisService).
 */
export function faixaDaNota(nota: number): { rotulo: string; tom: 'high' | 'mid' | 'low' } {
  if (nota >= 80) return { rotulo: 'Muito competitivo', tom: 'high' }
  if (nota >= 60) return { rotulo: 'Competitivo', tom: 'high' }
  if (nota >= 40) return { rotulo: 'Em desenvolvimento', tom: 'mid' }
  return { rotulo: 'Inicial', tom: 'low' }
}
