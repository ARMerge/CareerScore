import type { ResultadoProcessamento } from '../../types/models'
import { useAnalise } from '../../hooks/useAnalise'
import { usePlanoConcluidas } from '../../hooks/usePlanoConcluidas'
import { Button } from '../../components/ui/Button'
import { ReportCard } from '../../components/report/ReportCard'
import { SmallStat } from '../../components/report/SmallStat'
import { PlanoAcaoList } from '../../components/report/PlanoAcaoList'
import { RecursosEstudoList } from '../../components/report/RecursosEstudoList'
import { obterRecursosEstudo } from '../../data/recursosEstudo'

export function Plano({ resultado }: { resultado: ResultadoProcessamento }) {
  const { escolherSugestao } = useAnalise()
  const { analise } = resultado
  const { concluidas: tarefasConcluidas, alternar: alternarConclusao } = usePlanoConcluidas(analise.idAnalise)
  const totalConcluidas = Object.values(tarefasConcluidas).filter(Boolean).length
  const recursos = obterRecursosEstudo(analise.competenciasFaltantes)
  const hoje = new Date()
  const diasAte = (prazo: string) => {
    const alvo = new Date(`${prazo}T00:00:00`)
    return Math.round((alvo.getTime() - hoje.getTime()) / (1000 * 60 * 60 * 24))
  }
  const fases: Array<{ titulo: string; tarefas: typeof analise.planoAcao }> = [
    { titulo: 'Esta semana', tarefas: [] },
    { titulo: 'Próximas semanas', tarefas: [] },
    { titulo: 'Este mês e além', tarefas: [] },
  ]
  analise.planoAcao.forEach((tarefa) => {
    const dias = diasAte(tarefa.prazo)
    if (dias <= 7) fases[0].tarefas.push(tarefa)
    else if (dias <= 21) fases[1].tarefas.push(tarefa)
    else fases[2].tarefas.push(tarefa)
  })

  return (
    <div className="entrada grid grid-cols-1 gap-6 print:gap-3">
      <ReportCard title="Plano de ação com progresso">
        <p className="-mt-3 mb-3 text-xs text-muted">
          {totalConcluidas} de {analise.planoAcao.length} tarefas concluídas neste navegador.
        </p>
        <div
          role="progressbar"
          aria-label="Tarefas concluídas"
          aria-valuemin={0}
          aria-valuemax={analise.planoAcao.length}
          aria-valuenow={totalConcluidas}
          className="h-2 overflow-hidden rounded-full bg-line-soft"
        >
          <div
            className="h-full origin-left animate-grow rounded-full bg-score-high transition-all"
            style={{ width: `${(totalConcluidas / Math.max(1, analise.planoAcao.length)) * 100}%` }}
          />
        </div>
        {fases
          .filter((fase) => fase.tarefas.length > 0)
          .map((fase) => (
            <div key={fase.titulo}>
              <h3 className="mb-1 mt-5 text-sm font-semibold">{fase.titulo}</h3>
              <PlanoAcaoList tarefas={fase.tarefas} concluidas={tarefasConcluidas} onAlternarConclusao={alternarConclusao} />
            </div>
          ))}
      </ReportCard>

      <ReportCard title="Prioridade prática" className="break-inside-avoid">
        <div className="grid gap-3 lg:grid-cols-3">
          <SmallStat label="Agora" value="Executar tarefas de alta prioridade e candidatar nas vagas elegíveis." />
          <SmallStat label="Próximas semanas" value="Fechar competências faltantes que aparecem no relatório." />
          <SmallStat label="Retorno" value="Refazer a análise e comparar a evolução no histórico do score." />
        </div>
      </ReportCard>

      <ReportCard title="Recursos para desenvolver o que falta (gratuitos)">
        <RecursosEstudoList recursos={recursos} />
      </ReportCard>

      {resultado.sugestoesCarreira && resultado.sugestoesCarreira.length > 0 && (
        <ReportCard title="Caminhos profissionais para explorar">
          <div className="grid gap-4">
            <p className="text-sm leading-relaxed text-[var(--color-ink-soft)]">
              Como você ainda não definiu um objetivo profissional, estas sugestões são mais amplas e usam apenas evidências declaradas no seu perfil.
            </p>
            {resultado.sugestoesCarreira.map((sugestao) => (
              <div key={sugestao.id} className="rounded-lg border border-[var(--color-line)] p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold text-[var(--color-ink)]">{sugestao.area}</h3>
                    <p className="mt-1 text-sm text-[var(--color-ink-soft)]">{sugestao.mensagemCautelosa}</p>
                    <p className="mt-2 text-xs text-[var(--color-muted)]">
                      Afinidade estimada: {sugestao.afinidadeEstimada}% · confiança: {Math.round(sugestao.confianca * 100)}%
                    </p>
                  </div>
                  <Button variant="secondary" onClick={() => escolherSugestao(sugestao)}>
                    Usar como objetivo
                  </Button>
                </div>
                <div className="mt-3 grid gap-2 text-sm text-[var(--color-ink-soft)]">
                  <p><strong>Cargos de entrada:</strong> {sugestao.cargosEntrada.join(', ')}</p>
                  <p><strong>Evidências:</strong> {sugestao.evidencias.slice(0, 3).join(' ')}</p>
                  <p><strong>Lacunas:</strong> {sugestao.lacunas.slice(0, 3).join(', ')}</p>
                  <p><strong>Primeiro passo:</strong> {sugestao.acaoPraticaInicial}</p>
                </div>
              </div>
            ))}
          </div>
        </ReportCard>
      )}
    </div>
  )
}
