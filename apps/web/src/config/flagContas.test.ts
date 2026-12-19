import { describe, expect, it } from 'vitest'
import { contasVisiveis } from './flagContas'

describe('contasVisiveis', () => {
  it('fica desligada sem a variável', () => {
    expect(contasVisiveis(undefined, undefined)).toBe(false)
    expect(contasVisiveis('', 'preview')).toBe(false)
    expect(contasVisiveis('1', undefined)).toBe(false)
  })

  it('liga só com o valor "true"', () => {
    expect(contasVisiveis('true', undefined)).toBe(true)
    expect(contasVisiveis('true', 'preview')).toBe(true)
  })

  it('nunca liga no deploy de produção, mesmo com a variável', () => {
    expect(contasVisiveis('true', 'production')).toBe(false)
  })
})
