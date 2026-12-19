import { describe, expect, it } from 'vitest'
import { faixaDaNota } from './faixaDaNota'

describe('faixaDaNota', () => {
  it.each([
    [0, 'Inicial', 'low'],
    [39, 'Inicial', 'low'],
    [40, 'Em desenvolvimento', 'mid'],
    [59, 'Em desenvolvimento', 'mid'],
    [60, 'Competitivo', 'high'],
    [80, 'Muito competitivo', 'high'],
  ])('%i é %s', (nota, rotulo, tom) => {
    expect(faixaDaNota(nota)).toEqual({ rotulo, tom })
  })
})
