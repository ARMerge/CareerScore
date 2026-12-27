import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import { useState } from 'react'
import type { Competencia } from '../../types/models'
import { TipoCompetencia } from '../../types/enums'
import { Input } from '../ui/Input'
import { Button } from '../ui/Button'
import { competenciasReferenciaPorArea } from '../../data/competenciasReferencia'


const sugestoesComportamentais = [
  'Comunicação',
  'Trabalho em equipe',
  'Proatividade',
  'Resolução de problemas',
  'Adaptabilidade',
  'Pensamento crítico',
  'Organização',
  'Gestão do tempo',
]

function SugestoesChips({
  sugestoes,
  jaAdicionadas,
  onSelecionar,
}: {
  sugestoes: string[]
  jaAdicionadas: Set<string>
  onSelecionar: (nome: string) => void
}) {
  const disponiveis = sugestoes.filter((s) => !jaAdicionadas.has(s.toLowerCase()))
  if (disponiveis.length === 0) return null
  return (
    <div className="mb-3 flex flex-wrap items-center gap-1.5">
      <span className="mr-1 text-xs text-[var(--color-muted)]">Sugestões:</span>
      {disponiveis.map((s) => (
        <button
          key={s}
          type="button"
          onClick={() => onSelecionar(s)}
          className="min-h-8 cursor-pointer rounded px-2.5 py-1 text-[13px] text-ink-soft hover:bg-canvas-elevated hover:text-ink"
        >
          + {s}
        </button>
      ))}
    </div>
  )
}

function ListaTags({
  competencias,
  tipo,
  remover,
}: {
  competencias: Competencia[]
  tipo: TipoCompetencia
  remover: (id: string) => void
}) {
  const filtradas = competencias.filter((c) => c.tipo === tipo)
  if (filtradas.length === 0) {
    return <p className="text-sm text-[var(--color-muted)]">Nenhuma competência adicionada.</p>
  }
  return (
    <div className="flex flex-wrap gap-2">
      {filtradas.map((c) => (
        <span
          key={c.idCompetencia}
          className="inline-flex items-center gap-1 rounded bg-canvas-elevated py-0.5 pl-2.5 text-xs font-semibold text-ink-soft"
        >
          {c.nome}
          <button type="button" onClick={() => remover(c.idCompetencia)} aria-label={`Remover ${c.nome}`} className="size-8 cursor-pointer hover:text-ink">
            ×
          </button>
        </span>
      ))}
    </div>
  )
}

export function CompetenciasSection({ candidato, onChange }: SecaoProps) {
  const competencias = candidato.competencias
  const areaInteresse = candidato.areaInteresse.nome
  const adicionar = (nome: string, tipo: TipoCompetencia) => onChange(ops.adicionarCompetencia(nome, tipo))
  const remover = (id: string) => onChange(ops.removerCompetencia(id))
  const [tecnica, setTecnica] = useState('')
  const [comportamental, setComportamental] = useState('')

  const nomesAtuais = new Set(competencias.map((c) => c.nome.toLowerCase()))
  const sugestoesTecnicas = competenciasReferenciaPorArea[areaInteresse] ?? []

  function submeterTecnica(nomeForcado?: string) {
    const nome = nomeForcado ?? tecnica
    adicionar(nome, TipoCompetencia.TECNICA)
    if (!nomeForcado) setTecnica('')
  }
  function submeterComportamental(nomeForcado?: string) {
    const nome = nomeForcado ?? comportamental
    adicionar(nome, TipoCompetencia.COMPORTAMENTAL)
    if (!nomeForcado) setComportamental('')
  }

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h3 className="mb-1 text-sm font-semibold text-[var(--color-ink)]">Competências técnicas</h3>
        <p className="mb-3 text-xs text-[var(--color-muted)]">
          Clique nas sugestões abaixo ou escreva tecnologias e ferramentas separadas por vírgula.
        </p>
        <SugestoesChips
          sugestoes={sugestoesTecnicas}
          jaAdicionadas={nomesAtuais}
          onSelecionar={(s) => submeterTecnica(s)}
        />
        <div className="mb-3 flex flex-wrap gap-2">
          <Input
            aria-label="Nova competência técnica"
            placeholder="Ex: React, SQL, Excel, Photoshop..."
            value={tecnica}
            onChange={(e) => setTecnica(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), submeterTecnica())}
          />
          <Button variant="secondary" onClick={() => submeterTecnica()}>Adicionar</Button>
        </div>
        <ListaTags competencias={competencias} tipo={TipoCompetencia.TECNICA} remover={remover} />
      </div>

      <div>
        <h3 className="mb-1 text-sm font-semibold text-[var(--color-ink)]">Competências comportamentais</h3>
        <p className="mb-3 text-xs text-[var(--color-muted)]">
          Escreva suas soft skills separadas por vírgula ou escolha uma sugestão.
        </p>
        <SugestoesChips
          sugestoes={sugestoesComportamentais}
          jaAdicionadas={nomesAtuais}
          onSelecionar={(s) => submeterComportamental(s)}
        />
        <div className="mb-3 flex flex-wrap gap-2">
          <Input
            aria-label="Nova competência comportamental"
            placeholder="Ex: Comunicação, Trabalho em equipe..."
            value={comportamental}
            onChange={(e) => setComportamental(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), submeterComportamental())}
          />
          <Button variant="secondary" onClick={() => submeterComportamental()}>Adicionar</Button>
        </div>
        <ListaTags competencias={competencias} tipo={TipoCompetencia.COMPORTAMENTAL} remover={remover} />
      </div>
    </div>
  )
}
