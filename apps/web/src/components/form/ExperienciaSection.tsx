import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import type { ExperienciaProfissional } from '../../types/models'
import { Input } from '../ui/Input'
import { TextArea } from '../ui/TextArea'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'
import { DateInput } from './DateInput'


export function ExperienciaSection({ candidato, onChange }: SecaoProps) {
  const experiencias = candidato.experiencias
  const adicionar = () => onChange(ops.adicionarExperiencia())
  const atualizar = (id: string, patch: Partial<ExperienciaProfissional>) => onChange(ops.atualizarExperiencia(id, patch))
  const remover = (id: string) => onChange(ops.removerExperiencia(id))
  return (
    <div className="flex flex-col">
      {experiencias.length === 0 && (
        <p className="text-sm text-[var(--color-muted)]">
          Nenhuma experiência adicionada. Inclua estágios, freelas ou empregos formais.
        </p>
      )}
      {experiencias.map((exp, i) => (
        <div key={exp.idExperiencia} className="border-t border-line-soft py-5 first:border-t-0 first:pt-0">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-sm font-semibold text-ink">Experiência {i + 1}</span>
            <Button variant="ghost" onClick={() => remover(exp.idExperiencia)}>Remover</Button>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Empresa"
              value={exp.empresa}
              onChange={(e) => atualizar(exp.idExperiencia, { empresa: e.target.value })}
            />
            <Input
              label="Cargo"
              value={exp.cargo}
              onChange={(e) => atualizar(exp.idExperiencia, { cargo: e.target.value })}
            />
            <TextArea
              label="Descrição das atividades"
              value={exp.descricao}
              onChange={(e) => atualizar(exp.idExperiencia, { descricao: e.target.value })}
              className="sm:col-span-2"
            />
            <DateInput
              label="Início"
              value={exp.dataInicio}
              onChange={(valor) => atualizar(exp.idExperiencia, { dataInicio: valor })}
            />
            <DateInput
              label="Fim"
              value={exp.dataFim ?? ''}
              disabled={exp.empregoAtual}
              onChange={(valor) => atualizar(exp.idExperiencia, { dataFim: valor })}
            />
            <label className="flex items-center gap-2 text-sm text-[var(--color-ink-soft)] sm:col-span-2">
              <input
                type="checkbox"
                checked={exp.empregoAtual}
                onChange={(e) =>
                  atualizar(exp.idExperiencia, { empregoAtual: e.target.checked, dataFim: e.target.checked ? '' : exp.dataFim })
                }
              />
              Emprego atual
            </label>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {/\d/.test(exp.descricao) ? (
              <Badge tone="high">Resultado descrito</Badge>
            ) : (
              <Badge>Dica: inclua um número ou resultado para fortalecer a análise</Badge>
            )}
            {!exp.empregoAtual && exp.dataInicio && exp.dataFim && exp.dataFim < exp.dataInicio && (
              <Badge tone="low">O término vem antes do início</Badge>
            )}
          </div>
        </div>
      ))}
      <Button variant="secondary" onClick={adicionar} className="mt-2 self-start">
        + Adicionar experiência
      </Button>
    </div>
  )
}
