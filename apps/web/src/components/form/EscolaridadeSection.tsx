import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import type { Escolaridade, TipoFormacao } from '../../types/models'
import { StatusCurso } from '../../types/enums'
import { Input } from '../ui/Input'
import { Select } from '../ui/Select'
import { Button } from '../ui/Button'
import { DateInput } from './DateInput'


const opcoesStatus = Object.values(StatusCurso).map((v) => ({ value: v, label: v }))
const opcoesTipoFormacao: Array<{ value: TipoFormacao; label: string }> = [
  { value: 'ensino_fundamental', label: 'Ensino Fundamental' },
  { value: 'ensino_medio', label: 'Ensino Médio' },
  { value: 'ensino_tecnico', label: 'Ensino Técnico' },
  { value: 'tecnologo', label: 'Tecnólogo' },
  { value: 'bacharelado', label: 'Bacharelado' },
  { value: 'licenciatura', label: 'Licenciatura' },
  { value: 'pos_graduacao', label: 'Pós-graduação' },
  { value: 'mba', label: 'MBA' },
  { value: 'mestrado', label: 'Mestrado' },
  { value: 'doutorado', label: 'Doutorado' },
]

function mostraCurso(tipo?: TipoFormacao): boolean {
  return Boolean(tipo && tipo !== 'ensino_fundamental' && tipo !== 'ensino_medio')
}

function mostraInicio(tipo?: TipoFormacao): boolean {
  return Boolean(tipo && tipo !== 'ensino_fundamental' && tipo !== 'ensino_medio')
}

function rotuloCurso(tipo?: TipoFormacao): string {
  if (tipo === 'ensino_tecnico') return 'Nome do curso técnico'
  if (tipo === 'mestrado' || tipo === 'doutorado') return 'Nome do programa'
  return 'Nome do curso'
}

export function EscolaridadeSection({ candidato, onChange }: SecaoProps) {
  const escolaridades = candidato.escolaridades
  const adicionar = () => onChange(ops.adicionarEscolaridade())
  const atualizar = (id: string, patch: Partial<Escolaridade>) => onChange(ops.atualizarEscolaridade(id, patch))
  const remover = (id: string) => onChange(ops.removerEscolaridade(id))
  return (
    <div className="flex flex-col">
      {escolaridades.length === 0 && (
        <p className="text-sm text-[var(--color-muted)]">
          Nenhuma formação adicionada ainda. Inclua ensino médio, técnico, graduação ou pós-graduação quando fizer sentido para seu perfil.
        </p>
      )}
      {escolaridades.map((esc, i) => (
        <div key={esc.idEscolaridade} className="border-t border-line-soft py-5 first:border-t-0 first:pt-0">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-sm font-semibold text-ink">Formação {i + 1}</span>
            <Button variant="ghost" onClick={() => remover(esc.idEscolaridade)}>Remover</Button>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Select
              label="Tipo de formação"
              placeholder="Selecione"
              options={opcoesTipoFormacao}
              value={esc.tipoFormacao ?? ''}
              onChange={(e) =>
                atualizar(esc.idEscolaridade, {
                  tipoFormacao: e.target.value as TipoFormacao,
                  nivel: e.target.value,
                  curso: mostraCurso(e.target.value as TipoFormacao) ? esc.curso : '',
                  dataInicio: mostraInicio(e.target.value as TipoFormacao) ? esc.dataInicio : '',
                })
              }
            />
            <Input
              label="Instituição/escola"
              value={esc.instituicao}
              onChange={(e) => atualizar(esc.idEscolaridade, { instituicao: e.target.value })}
            />
            {mostraCurso(esc.tipoFormacao) && (
              <Input
                label={rotuloCurso(esc.tipoFormacao)}
                value={esc.curso}
                onChange={(e) => atualizar(esc.idEscolaridade, { curso: e.target.value })}
              />
            )}
            <Select
              label="Status"
              options={opcoesStatus}
              value={esc.status}
              onChange={(e) => atualizar(esc.idEscolaridade, { status: e.target.value as StatusCurso })}
            />
            {mostraInicio(esc.tipoFormacao) && (
              <DateInput
                label="Início"
                value={esc.dataInicio}
                onChange={(valor) => atualizar(esc.idEscolaridade, { dataInicio: valor })}
              />
            )}
            <DateInput
              label={mostraInicio(esc.tipoFormacao) ? 'Fim (ou previsão)' : 'Ano de conclusão ou previsão'}
              value={esc.dataFim ?? ''}
              onChange={(valor) => atualizar(esc.idEscolaridade, { dataFim: valor })}
            />
          </div>
        </div>
      ))}
      <Button variant="secondary" onClick={adicionar} className="mt-2 self-start">
        + Adicionar formação
      </Button>
    </div>
  )
}
