import { useMemo, useState } from 'react'
import type { Candidato, Curriculo } from '../../types/models'
import { FormatoCurriculo, TipoCompetencia, TipoLink } from '../../types/enums'
import { analysisService } from '../../services/analysisService'
import { gerarId } from '../../utils/id'
import { Button } from '../ui/Button'
import { Input } from '../ui/Input'
import { Badge } from '../ui/Badge'
import { ScoreAnel } from '../ui/ScoreAnel'

function temCompetencia(candidato: Candidato, nome: string): boolean {
  return candidato.competencias.some((competencia) => competencia.nome.toLowerCase() === nome.toLowerCase())
}

function montarCandidatoSimulado(
  candidato: Candidato,
  opcoes: { react: boolean; evidencia: boolean; curriculo: boolean; competenciaExtra: string },
): Candidato {
  const competencias = [...candidato.competencias]
  const adicionarCompetencia = (nome: string) => {
    if (!nome.trim() || competencias.some((competencia) => competencia.nome.toLowerCase() === nome.trim().toLowerCase())) return
    competencias.push({
      idCompetencia: gerarId('sim-comp'),
      nome: nome.trim(),
      tipo: TipoCompetencia.TECNICA,
    })
  }

  if (opcoes.react) adicionarCompetencia('React')
  adicionarCompetencia(opcoes.competenciaExtra)

  const links = [...candidato.links]
  if (opcoes.evidencia && !links.some((link) => /github|portfolio|portf|behance|dribbble/i.test(`${link.tipo} ${link.url}`))) {
    links.push({
      idLink: gerarId('sim-link'),
      tipo: TipoLink.PORTFOLIO,
      url: 'https://portfolio.example.com',
    })
  }

  const curriculo: Curriculo | undefined = opcoes.curriculo
    ? candidato.curriculo ?? {
        idCurriculo: gerarId('sim-curr'),
        nomeArquivo: 'Curriculo_simulado.pdf',
        formato: FormatoCurriculo.PDF,
        dataUpload: new Date().toISOString(),
      }
    : undefined

  return { ...candidato, competencias, links, curriculo }
}

export function ScoreSimulator({ candidato, scoreAtual }: { candidato: Candidato; scoreAtual: number }) {
  const [react, setReact] = useState(!temCompetencia(candidato, 'React'))
  const [evidencia, setEvidencia] = useState(!candidato.links.some((link) => /github|portfolio|portf|behance|dribbble/i.test(`${link.tipo} ${link.url}`)))
  const [curriculo, setCurriculo] = useState(true)
  const [competenciaExtra, setCompetenciaExtra] = useState('')

  const scoreSimulado = useMemo(() => {
    const simulado = montarCandidatoSimulado(candidato, { react, evidencia, curriculo, competenciaExtra })
    return analysisService.calcularScore(simulado)
  }, [candidato, competenciaExtra, curriculo, evidencia, react])

  const delta = scoreSimulado - scoreAtual

  return (
    <div>
      <p className="-mt-3 mb-4 text-xs text-muted">Teste mudanças sem alterar seu perfil.</p>
      <div className="grid items-center gap-6 lg:grid-cols-2">
        <div className="grid gap-3 text-sm text-ink-soft">
          <label className="flex items-center gap-3">
            <input type="checkbox" checked={react} onChange={(e) => setReact(e.target.checked)} />
            React
          </label>
          <label className="flex items-center gap-3">
            <input type="checkbox" checked={evidencia} onChange={(e) => setEvidencia(e.target.checked)} />
            Evidência pública de projeto
          </label>
          <label className="flex items-center gap-3">
            <input type="checkbox" checked={curriculo} onChange={(e) => setCurriculo(e.target.checked)} />
            Currículo anexado
          </label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input
              label="Competência extra"
              value={competenciaExtra}
              onChange={(e) => setCompetenciaExtra(e.target.value)}
            />
            <Button variant="secondary" className="self-end" onClick={() => setCompetenciaExtra('')}>
              Limpar
            </Button>
          </div>
        </div>

        <div className="flex items-center gap-4" aria-live="polite">
          <ScoreAnel
            valor={scoreSimulado}
            descricao={`Score simulado ${scoreSimulado} de 100`}
            legenda="de 100"
            className="size-28 shrink-0"
          />
          <div>
            <Badge tone={delta > 0 ? 'high' : delta < 0 ? 'low' : 'neutral'}>
              {delta === 0 ? 'Sem mudança' : `${delta > 0 ? '+' : ''}${delta} pontos`}
            </Badge>
            <p className="mt-2 text-xs text-muted">Score simulado</p>
          </div>
        </div>
      </div>
    </div>
  )
}
