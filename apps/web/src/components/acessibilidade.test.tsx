// @vitest-environment happy-dom
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it } from 'vitest'
import { ConfirmDialog } from './ui/ConfirmDialog'
import { Input } from './ui/Input'
import { Select } from './ui/Select'
import { TextArea } from './ui/TextArea'

let root: Root | undefined
afterEach(() => {
  act(() => root?.unmount())
  document.body.innerHTML = ''
})

function montar(no: React.ReactNode) {
  const alvo = document.body.appendChild(document.createElement('div'))
  root = createRoot(alvo)
  act(() => root!.render(no))
}

const tab = (shift = false) =>
  act(() => void document.activeElement!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab', shiftKey: shift, bubbles: true })))

describe('campos', () => {
  it('ligam o rótulo ao campo mesmo sem id', () => {
    montar(
      <>
        <Input label="Empresa" />
        <Select label="Nível" options={[]} />
        <TextArea label="Descrição" />
      </>,
    )
    for (const campo of document.querySelectorAll<HTMLInputElement>('input, select, textarea')) {
      expect(campo.labels).toHaveLength(1)
    }
  })

  it('anunciam o erro e o ligam ao campo', () => {
    const html = renderToStaticMarkup(<Input id="nome" label="Nome" error="Informe o nome." />)
    expect(html).toContain('aria-describedby="nome-ajuda"')
    expect(html).toMatch(/<span id="nome-ajuda" role="alert"[^>]*>Informe o nome\./)
  })

  it('não escondem o contorno de foco', () => {
    expect(renderToStaticMarkup(<Input label="a" />)).not.toContain('outline-none')
    expect(renderToStaticMarkup(<Select label="a" options={[]} />)).not.toContain('outline-none')
    expect(renderToStaticMarkup(<TextArea label="a" />)).not.toContain('outline-none')
  })
})

describe('diálogo', () => {
  it('leva o foco para dentro, prende o Tab e devolve o foco ao fechar', () => {
    const abrir = document.body.appendChild(document.createElement('button'))
    abrir.focus()
    const dialogo = (aberto: boolean) => (
      <ConfirmDialog
        aberto={aberto}
        titulo="t"
        mensagem="m"
        acaoSecundaria={{ rotulo: 'Cancelar', onClick: () => {} }}
        acaoPrimaria={{ rotulo: 'Apagar', onClick: () => {} }}
        onFechar={() => {}}
      />
    )
    montar(dialogo(true))
    const [cancelar, apagar] = document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')
    expect(document.activeElement).toBe(cancelar)
    tab(true)
    expect(document.activeElement).toBe(apagar)
    tab()
    expect(document.activeElement).toBe(cancelar)
    act(() => root!.render(dialogo(false)))
    expect(document.activeElement).toBe(abrir)
  })
})
