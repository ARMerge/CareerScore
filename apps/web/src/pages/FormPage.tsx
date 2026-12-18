import { useState } from 'react'
import type { Candidato } from '../types/models'
import { usePerfil } from '../hooks/usePerfil'
import type { ErrosValidacao } from '../services/validationService'
import { StepIndicator } from '../components/form/StepIndicator'
import { secoes } from '../components/form/secoes'
import { Button } from '../components/ui/Button'

interface FormPageProps {
  onConcluir: (candidato: Candidato) => void
}

const etapas = [
  { rotulo: 'Perfil e área de interesse', secoes: ['dados', 'area'] },
  { rotulo: 'Objetivo profissional', secoes: ['objetivo', 'preferencias'] },
  { rotulo: 'Escolaridade', secoes: ['escolaridade'] },
  { rotulo: 'Experiência', secoes: ['experiencia'] },
  { rotulo: 'Competências', secoes: ['competencias'] },
  { rotulo: 'Certificados', secoes: ['certificados'] },
  { rotulo: 'Idiomas', secoes: ['idiomas'] },
  { rotulo: 'Links profissionais', secoes: ['links'] },
  { rotulo: 'Currículo', secoes: ['curriculo'] },
]

export function FormPage({ onConcluir }: FormPageProps) {
  const form = usePerfil()
  const [etapaAtual, setEtapaAtual] = useState(0)
  const [erros, setErros] = useState<ErrosValidacao>({})
  const daEtapa = etapas[etapaAtual].secoes.map((id) => secoes.find((s) => s.id === id)!)

  function validarEtapaAtual(): boolean {
    const novosErros: ErrosValidacao = Object.assign({}, ...daEtapa.map((s) => s.validar(form.candidato)))
    setErros(novosErros)
    return Object.keys(novosErros).length === 0
  }

  function avancar() {
    if (!validarEtapaAtual()) return
    if (etapaAtual === etapas.length - 1) {
      onConcluir(form.candidato)
      return
    }
    setEtapaAtual((e) => Math.min(e + 1, etapas.length - 1))
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function voltar() {
    setEtapaAtual((e) => Math.max(e - 1, 0))
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div>
      <div className="mx-auto max-w-2xl">
        <div className="mb-3 flex justify-end">
          <button
            type="button"
            onClick={() => {
              const confirmado = window.confirm(
                'Isso vai apagar todos os dados preenchidos neste navegador e recomeçar o formulário do zero. Deseja continuar?',
              )
              if (!confirmado) return
              form.limparRascunho()
              setEtapaAtual(0)
              setErros({})
            }}
            className="text-xs font-medium text-[var(--color-muted)] hover:text-[var(--color-score-low)] hover:underline"
          >
            Limpar rascunho e recomeçar
          </button>
        </div>
        <StepIndicator etapas={etapas.map((e) => e.rotulo)} etapaAtual={etapaAtual} />

        <div className="rounded-2xl border border-[var(--color-line)] bg-[var(--color-canvas-raised)] p-8">
          {daEtapa.map(({ id, componente: Secao }, i) => (
            <div key={id} className={i > 0 ? 'mt-8 border-t border-[var(--color-line)] pt-6' : ''}>
              <Secao candidato={form.candidato} onChange={form.atualizar} erros={erros} />
            </div>
          ))}
        </div>

        <div className="mt-6 flex justify-between">
          <Button variant="ghost" onClick={voltar} disabled={etapaAtual === 0}>
            Voltar
          </Button>
          <Button onClick={avancar}>
            {etapaAtual === etapas.length - 1 ? 'Gerar minha análise' : 'Continuar'}
          </Button>
        </div>
      </div>
    </div>
  )
}
