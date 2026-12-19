import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import type {
  Candidato,
  ModoObjetivoProfissional,
  NivelSenioridadeAlvo,
  OpcaoObjetivoProfissional,
  TipoContratoAceito,
} from '../../types/models'
import { Modalidade } from '../../types/enums'
import { Input } from '../ui/Input'
import { Select } from '../ui/Select'
import { Chip } from '../ui/Chip'
import { Button } from '../ui/Button'
import { contratosAoAlterarNivel, contratosVisiveisParaNivel } from '../../services/objetivoContratoService'
import { ajustarModalidadePreferida } from '../../services/modalidadePreferenciaService'


const niveis: NivelSenioridadeAlvo[] = [
  'Aprendiz',
  'Estágio',
  'Trainee',
  'Auxiliar',
  'Assistente',
  'Júnior',
  'Pleno',
  'Sênior',
  'Especialista',
  'Coordenação',
  'Gerência',
  'Indiferente',
]

const contratos: TipoContratoAceito[] = ['CLT', 'PJ', 'Temporário', 'Freelance', 'Cooperado', 'Indiferente']
const modalidades = [Modalidade.REMOTO, Modalidade.HIBRIDO, Modalidade.PRESENCIAL]

function separarLista(valor: string): string[] {
  return valor
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

function juntarLista(valor: string[]): string {
  return valor.join(', ')
}

function alternarItem<T>(itens: T[], item: T): T[] {
  return itens.includes(item) ? itens.filter((atual) => atual !== item) : [...itens, item]
}

function criarOpcao(indice: number): OpcaoObjetivoProfissional {
  return {
    id: `objetivo-${Date.now()}-${indice}`,
    cargoOuArea: '',
    nivelAlvo: 'Indiferente',
    tiposContratoAceitos: ['Indiferente'],
    modalidadesAceitas: [Modalidade.REMOTO, Modalidade.HIBRIDO, Modalidade.PRESENCIAL],
    modalidadePreferida: undefined,
  }
}

export function ObjetivoProfissionalSection({ candidato, onChange, erros }: SecaoProps) {
  const atualizarCampo = <K extends keyof Candidato>(campo: K, valor: Candidato[K]) =>
    onChange(ops.atualizarCampo(campo, valor))
  const objetivo = candidato.objetivoProfissional

  const atualizarObjetivo = (patch: Partial<typeof objetivo>) => {
    const proximo = { ...objetivo, ...patch }
    atualizarCampo('objetivoProfissional', proximo)
    const primeiraOpcao = proximo.opcoes[0]
    if (primeiraOpcao?.modalidadesAceitas.length) {
      atualizarCampo('modalidadesPreferidas', primeiraOpcao.modalidadesAceitas)
    }
  }

  function definirModo(modo: ModoObjetivoProfissional) {
    atualizarObjetivo({
      modo,
      opcoes: modo === 'definido' && objetivo.opcoes.length === 0 ? [criarOpcao(0)] : objetivo.opcoes,
    })
  }

  function atualizarOpcao(indice: number, patch: Partial<OpcaoObjetivoProfissional>) {
    atualizarObjetivo({
      opcoes: objetivo.opcoes.map((opcao, i) => (i === indice ? { ...opcao, ...patch } : opcao)),
    })
  }

  function adicionarOpcao() {
    if (objetivo.opcoes.length >= 3) return
    atualizarObjetivo({ opcoes: [...objetivo.opcoes, criarOpcao(objetivo.opcoes.length)] })
  }

  function removerOpcao(indice: number) {
    const restantes = objetivo.opcoes.filter((_, i) => i !== indice)
    atualizarObjetivo({ opcoes: restantes.length > 0 ? restantes : [criarOpcao(0)] })
  }

  function alternarModalidadeOpcao(indice: number, modalidade: Modalidade) {
    const opcao = objetivo.opcoes[indice]
    const modalidadesAceitas = alternarItem(opcao.modalidadesAceitas, modalidade)
    atualizarOpcao(indice, {
      modalidadesAceitas,
      modalidadePreferida: ajustarModalidadePreferida(modalidadesAceitas, opcao.modalidadePreferida),
    })
  }

  function alternarContratoOpcao(indice: number, contrato: TipoContratoAceito) {
    const opcao = objetivo.opcoes[indice]
    const atual = opcao.tiposContratoAceitos
    const proximo = atual.includes(contrato)
      ? atual.filter((item) => item !== contrato)
      : [...atual.filter((item) => item !== 'Indiferente'), contrato]
    atualizarOpcao(indice, { tiposContratoAceitos: contrato === 'Indiferente' ? ['Indiferente'] : proximo })
  }

  function alterarNivelOpcao(indice: number, nivelAlvo: NivelSenioridadeAlvo) {
    const opcao = objetivo.opcoes[indice]
    atualizarOpcao(indice, {
      nivelAlvo,
      tiposContratoAceitos: contratosAoAlterarNivel(nivelAlvo, opcao.tiposContratoAceitos),
    })
  }

  return (
    <div className="grid gap-6">
      <p className="text-sm leading-relaxed text-muted">
          Informe até três caminhos que quer buscar agora, ou escolha a descoberta assistida se ainda estiver explorando possibilidades.
      </p>

      <fieldset className="grid gap-2">
        <legend className="mb-2 text-xs font-semibold text-ink-soft">Você já sabe o que quer?</legend>
        <div className="flex flex-wrap gap-2">
          <Chip marcado={objetivo.modo === 'definido'} onClick={() => definirModo('definido')}>Já sei o que quero</Chip>
          <Chip marcado={objetivo.modo === 'exploracao'} onClick={() => definirModo('exploracao')}>Ainda não sei</Chip>
        </div>
        {erros.modo && <span role="alert" className="text-xs text-score-low">{erros.modo}</span>}
      </fieldset>

      {objetivo.modo === 'definido' && (
        <div className="grid gap-4">
          <p className="text-sm text-[var(--color-muted)]">Adicione de 1 a 3 objetivos. O primeiro será usado como prioridade inicial.</p>
          {objetivo.opcoes.map((opcao, indice) => (
            <div key={opcao.id} className="grid gap-4 rounded-lg border border-line-soft p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="text-sm font-semibold text-[var(--color-ink)]">Objetivo {indice + 1}</span>
                {objetivo.opcoes.length > 1 && (
                  <button type="button" className="text-sm font-medium text-[var(--color-score-low)]" onClick={() => removerOpcao(indice)}>
                    Remover
                  </button>
                )}
              </div>

              <Input
                id={`opcao_${indice}`}
                label="Cargo ou área desejada"
                placeholder="Ex: Assistente Administrativo, RH, Vendas"
                value={opcao.cargoOuArea}
                onChange={(e) => atualizarOpcao(indice, { cargoOuArea: e.target.value })}
                error={erros[`opcao_${indice}`]}
              />

              <Select
                label="Nível pretendido"
                value={opcao.nivelAlvo ?? 'Indiferente'}
                options={niveis.map((nivel) => ({ value: nivel, label: nivel }))}
                onChange={(e) => alterarNivelOpcao(indice, e.target.value as NivelSenioridadeAlvo)}
              />

              <fieldset className="grid gap-2">
                <legend className="mb-2 text-xs font-semibold text-ink-soft">Modalidades aceitas</legend>
                <div className="flex flex-wrap gap-2">
                  {modalidades.map((modalidade) => (
                    <Chip key={modalidade} marcado={opcao.modalidadesAceitas.includes(modalidade)} onClick={() => alternarModalidadeOpcao(indice, modalidade)}>
                      {modalidade}
                    </Chip>
                  ))}
                </div>
                {erros[`modalidades_${indice}`] && <span role="alert" className="text-xs text-[var(--color-score-low)]">{erros[`modalidades_${indice}`]}</span>}
              </fieldset>

              {opcao.modalidadesAceitas.length > 0 && (
                <Select
                  label="Modalidade preferida"
                  value={opcao.modalidadePreferida ?? ''}
                  options={[
                    ...(opcao.modalidadesAceitas.length === 1 ? [] : [{ value: '', label: 'Sem preferência' }]),
                    ...opcao.modalidadesAceitas.map((modalidade) => ({ value: modalidade, label: modalidade })),
                  ]}
                  onChange={(e) => atualizarOpcao(indice, { modalidadePreferida: e.target.value ? e.target.value as Modalidade : undefined })}
                />
              )}

              {contratosVisiveisParaNivel(opcao.nivelAlvo) && (
                <fieldset className="grid gap-2 transition-all duration-200 ease-out">
                  <legend className="mb-2 text-xs font-semibold text-ink-soft">Tipos de contrato aceitos</legend>
                  <div className="flex flex-wrap gap-2">
                    {contratos.map((contrato) => (
                      <Chip key={contrato} marcado={opcao.tiposContratoAceitos.includes(contrato)} onClick={() => alternarContratoOpcao(indice, contrato)}>
                        {contrato === 'Freelance' ? 'Freelancer' : contrato}
                      </Chip>
                    ))}
                  </div>
                  {erros[`contratos_${indice}`] && <span role="alert" className="text-xs text-[var(--color-score-low)]">{erros[`contratos_${indice}`]}</span>}
                </fieldset>
              )}
            </div>
          ))}
          {erros.opcoes && <span role="alert" className="text-xs text-[var(--color-score-low)]">{erros.opcoes}</span>}
          <Button variant="ghost" className="justify-self-start" disabled={objetivo.opcoes.length >= 3} onClick={adicionarOpcao}>
            Adicionar objetivo (até 3)
          </Button>
        </div>
      )}

      {objetivo.modo === 'exploracao' && (
        <div className="grid gap-4">
          <p className="text-sm text-[var(--color-muted)]">
            Você pode continuar sem escolher cargo, área, nível ou tecnologia. O CareerScore usará competências, experiências, formação, idiomas, certificados e interesses para sugerir caminhos possíveis.
          </p>
          {erros.preferenciasExploracao && <span role="alert" className="text-xs text-[var(--color-score-low)]">{erros.preferenciasExploracao}</span>}
          <Input
            label="Interesses"
            placeholder="Ex: saúde, tecnologia, design, logística, educação"
            value={juntarLista(objetivo.preferenciasExploracao.interesses)}
            onChange={(e) =>
              atualizarObjetivo({
                preferenciasExploracao: {
                  interesses: separarLista(e.target.value),
                },
              })
            }
            hint="Separe por vírgulas."
          />
        </div>
      )}
    </div>
  )
}
