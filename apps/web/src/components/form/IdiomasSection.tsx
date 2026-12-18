import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import type { Idioma } from '../../types/models'
import { NivelProficiencia } from '../../types/enums'
import { Input } from '../ui/Input'
import { Select } from '../ui/Select'
import { Button } from '../ui/Button'


const opcoesNivel = Object.values(NivelProficiencia).map((v) => ({ value: v, label: v }))

export function IdiomasSection({ candidato, onChange }: SecaoProps) {
  const idiomas = candidato.idiomas
  const adicionar = (nome?: string) => onChange(ops.adicionarIdioma(nome))
  const atualizar = (id: string, patch: Partial<Idioma>) => onChange(ops.atualizarIdioma(id, patch))
  const remover = (id: string) => onChange(ops.removerIdioma(id))
  function separarIdiomas(id: string, valor: string) {
    const partes = valor.split(',').map((item) => item.trim()).filter(Boolean)
    if (partes.length <= 1) return
    atualizar(id, { nome: partes[0] })
    partes.slice(1).forEach((nome) => adicionar(nome))
  }

  return (
    <div className="flex flex-col gap-3">
      {idiomas.length === 0 && (
        <p className="text-sm text-[var(--color-muted)]">Nenhum idioma adicionado além do português.</p>
      )}
      {idiomas.map((idioma) => (
        <div key={idioma.idIdioma} className="grid items-end gap-3 sm:grid-cols-[1fr_11rem_auto]">
          <Input
            label="Idioma"
            placeholder="Inglês, Espanhol..."
            value={idioma.nome}
            onChange={(e) => atualizar(idioma.idIdioma, { nome: e.target.value })}
            onBlur={(e) => separarIdiomas(idioma.idIdioma, e.target.value)}
          />
          <Select
            label="Nível"
            options={opcoesNivel}
            value={idioma.nivelProficiencia}
            onChange={(e) => atualizar(idioma.idIdioma, { nivelProficiencia: e.target.value as NivelProficiencia })}
          />
          <Button variant="ghost" onClick={() => remover(idioma.idIdioma)}>Remover</Button>
        </div>
      ))}
      <Button variant="secondary" onClick={() => adicionar()} className="self-start">
        + Adicionar idioma
      </Button>
    </div>
  )
}
