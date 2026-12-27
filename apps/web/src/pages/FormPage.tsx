import { useState, type FocusEvent } from 'react'
import { useNavigate, useParams } from 'react-router'
import type { Candidato } from '../types/models'
import { usePerfil } from '../hooks/usePerfil'
import { useAnalise } from '../hooks/useAnalise'
import type { ErrosValidacao } from '../services/validationService'
import { abasDoPerfil, secoes, secoesPendentes, situacaoDaAba, type AbaPerfil, type Secao } from '../components/form/secoes'
import { Abas } from '../components/ui/Abas'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'

interface FormPageProps {
  onConcluir: (candidato: Candidato) => void
}

/** Erros que aparecem assim que existem, porque só surgem de uma escolha da pessoa. */
const SEMPRE_VISIVEIS = /^(modalidades|modalidadePreferida|contratos)_/

function nomeDaPendencia(secao: Secao): string {
  return secao.obrigatoria ? secao.rotulo.toLowerCase() : `corrigir ${secao.rotulo.toLowerCase()}`
}

function Marca({ situacao }: { situacao: ReturnType<typeof situacaoDaAba> }) {
  if (situacao === 'vazia') return null
  if (situacao === 'preenchida') {
    return (
      <span className="ml-2 text-[11px] font-semibold text-score-high">
        <span aria-hidden="true">✓</span>
        <span className="sr-only">(preenchido)</span>
      </span>
    )
  }
  return (
    <span className="ml-2 inline-block size-[7px] rounded-full bg-score-mid align-middle">
      <span className="sr-only">(item obrigatório pendente)</span>
    </span>
  )
}

export function FormPage({ onConcluir }: FormPageProps) {
  const { candidato, atualizar, limparRascunho } = usePerfil()
  const { resultado } = useAnalise()
  const navigate = useNavigate()
  const parametro = useParams().aba
  const aba = abasDoPerfil.find((a) => a.id === parametro) ?? abasDoPerfil[0]
  /** Abas já visitadas e deixadas, e campos que já perderam o foco: só neles o erro aparece. */
  const [revisadas, setRevisadas] = useState<ReadonlySet<AbaPerfil>>(new Set())
  const [tocados, setTocados] = useState<ReadonlySet<string>>(new Set())
  const [confirmando, setConfirmando] = useState(false)

  const pendentes = secoesPendentes(candidato)
  const obrigatorias = secoes.filter((s) => s.obrigatoria)
  const atendidas = obrigatorias.filter((s) => !pendentes.includes(s)).length
  const pronto = pendentes.length === 0

  const erros: ErrosValidacao = {}
  for (const secao of secoes) {
    for (const [campo, mensagem] of Object.entries(secao.validar(candidato))) {
      const arquivoRecusado = campo === 'curriculo' && candidato.curriculo
      if (revisadas.has(secao.aba) || tocados.has(campo) || SEMPRE_VISIVEIS.test(campo) || arquivoRecusado) {
        erros[campo] = mensagem
      }
    }
  }

  function abrirAba(id: AbaPerfil, revisar = false) {
    setRevisadas((atuais) => {
      const proximas = new Set(atuais).add(aba.id)
      return revisar ? proximas.add(id) : proximas
    })
    navigate(`/perfil/${id}`)
  }

  function aoPerderFoco(e: FocusEvent<HTMLElement>) {
    const { id } = e.target
    if (id) setTocados((atuais) => new Set(atuais).add(id))
  }

  function recomecar() {
    limparRascunho()
    setRevisadas(new Set())
    setTocados(new Set())
    setConfirmando(false)
    navigate('/perfil')
  }

  return (
    <div className="entrada space-y-6">
      {!resultado && (
        <p className="max-w-2xl text-sm text-ink-soft">
          Preencha seu perfil em etapas. Só o essencial é obrigatório; quanto mais você informar, mais precisa fica a análise.
        </p>
      )}

      <Card>
        <div className="mb-2 flex flex-wrap justify-between gap-2">
          <h2 className="font-display text-lg font-bold">{resultado ? 'Dados para a análise' : 'Antes de analisar'}</h2>
          <span className="text-xs text-muted">
            Obrigatórios: {atendidas} de {obrigatorias.length}
          </span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-line" aria-hidden="true">
          <div
            className="h-full origin-left animate-grow rounded-full bg-score-high transition-all duration-300"
            style={{ width: `${(atendidas / obrigatorias.length) * 100}%` }}
          />
        </div>
        <p className="mt-3 text-xs text-muted">
          {pronto
            ? 'Tudo que é obrigatório está preenchido. O restante é opcional, mas melhora a análise.'
            : 'Preencha os itens abaixo. O restante é opcional, mas melhora a análise.'}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {pronto && (
            <span className="rounded bg-score-high-soft px-2.5 py-1 text-xs font-semibold text-score-high">Nada pendente</span>
          )}
          {pendentes.map((secao) => (
            <button
              key={secao.id}
              type="button"
              onClick={() => abrirAba(secao.aba, true)}
              className="min-h-8 cursor-pointer rounded bg-score-mid-soft px-2.5 py-1 text-xs font-semibold text-score-mid hover:brightness-125"
            >
              {secao.obrigatoria ? 'Obrigatório' : 'Corrigir'}: {secao.rotulo} →
            </button>
          ))}
        </div>
      </Card>

      <Abas
        rotulo="Partes do perfil"
        atual={aba.id}
        onSelecionar={(id) => abrirAba(id)}
        itens={abasDoPerfil.map((a) => ({ id: a.id, rotulo: a.rotulo, marca: <Marca situacao={situacaoDaAba(a.id, candidato)} /> }))}
      />

      <Card>
        <div className="mb-5">
          <h2 className="font-display text-lg font-bold">{aba.titulo}</h2>
          {aba.descricao && <p className="mt-0.5 text-xs text-muted">{aba.descricao}</p>}
        </div>

        <div onBlur={aoPerderFoco} className="space-y-5">
          {secoes
            .filter((s) => s.aba === aba.id)
            .map(({ id, titulo, separada, componente: Secao }) => (
              <div key={id} className={separada ? 'border-t border-line-soft pt-5' : ''}>
                {titulo && <h3 className="font-display mb-3 text-sm font-semibold">{titulo}</h3>}
                <Secao candidato={candidato} onChange={atualizar} erros={erros} />
              </div>
            ))}
        </div>

        <div className="mt-6 border-t border-line-soft pt-4">
          <div className="flex justify-end">
            <Button onClick={() => onConcluir(candidato)} disabled={!pronto} aria-describedby={pronto ? undefined : 'porque'}>
              {resultado ? 'Recalcular análise' : 'Analisar meu perfil'}
            </Button>
          </div>
          {!pronto && (
            <p id="porque" className="mt-2 text-right text-xs text-muted">
              Para analisar, falta: {pendentes.map(nomeDaPendencia).join(', ')}.
            </p>
          )}
        </div>
      </Card>

      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setConfirmando(true)}
          className="min-h-8 cursor-pointer text-xs font-medium text-muted hover:text-score-low hover:underline"
        >
          Limpar rascunho e recomeçar
        </button>
      </div>

      <ConfirmDialog
        aberto={confirmando}
        titulo="Limpar rascunho e recomeçar?"
        mensagem="Isso vai apagar todos os dados preenchidos neste navegador e recomeçar o formulário do zero."
        acaoSecundaria={{ rotulo: 'Cancelar', onClick: () => setConfirmando(false) }}
        acaoPrimaria={{ rotulo: 'Apagar e recomeçar', onClick: recomecar }}
        onFechar={() => setConfirmando(false)}
      />
    </div>
  )
}
