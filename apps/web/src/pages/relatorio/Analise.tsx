import type { ItemChecklistPerfil, ResultadoProcessamento } from '../../types/models'
import { useAnalise } from '../../hooks/useAnalise'
import { ReportCard } from '../../components/report/ReportCard'
import { SmallStat } from '../../components/report/SmallStat'
import { ExportarPdfButton } from '../../components/report/ExportarPdfButton'
import { Button } from '../../components/ui/Button'
import { ScoreBreakdownChart } from '../../components/report/ScoreBreakdownChart'
import { ScoreHistoryChart } from '../../components/report/ScoreHistoryChart'
import { BenchmarkCard } from '../../components/report/BenchmarkCard'
import { ScoreSimulator } from '../../components/report/ScoreSimulator'
import { PrivacyNotice } from '../../components/report/PrivacyNotice'
import { rotuloNivelAtual } from '../../services/nivelAtualService'

const rotuloImportanciaChecklist: Record<ItemChecklistPerfil['importancia'], string> = {
  obrigatorio: 'Obrigatório',
  recomendado: 'Recomendado',
  opcional: 'Opcional',
  nao_aplicavel: 'Não se aplica',
}

const rotuloStatusChecklist: Record<ItemChecklistPerfil['status'], string> = {
  atendido: 'Atendido',
  pendente: 'Pendente',
  opcional: 'Opcional',
  nao_aplicavel: 'Não se aplica',
}

const classeStatusChecklist: Record<ItemChecklistPerfil['status'], string> = {
  atendido: 'border-score-high/25 bg-score-high/10 text-[var(--color-score-high)]',
  pendente: 'border-score-low/25 bg-score-low/10 text-[var(--color-score-low)]',
  opcional: 'border-primary/25 bg-primary/10 text-[var(--color-primary)]',
  nao_aplicavel: 'border-[var(--color-line)] bg-[var(--color-well)] text-[var(--color-muted)]',
}

function obterLink(candidato: ResultadoProcessamento['candidato'], tipo: string): string | undefined {
  return candidato.links.find((link) => link.tipo.toLowerCase().includes(tipo.toLowerCase()))?.url
}

function formatarDataAnalise(iso: string): string {
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(iso))
}

function obterRotuloObjetivo(candidato: ResultadoProcessamento['candidato']): string | undefined {
  if (candidato.objetivoProfissional.modo !== 'definido') return undefined
  const objetivo = candidato.objetivoProfissional.opcoes[0]
  if (!objetivo) return undefined
  const cargo = objetivo.cargoOuArea.trim()
  const nivel = objetivo.nivelAlvo && objetivo.nivelAlvo !== 'Indiferente' ? objetivo.nivelAlvo : undefined
  if (cargo && nivel) return `Objetivo: ${nivel} em ${cargo}`
  if (cargo) return `Objetivo: ${cargo}`
  if (nivel) return `Objetivo: ${nivel}`
  return undefined
}

export function Analise({ resultado }: { resultado: ResultadoProcessamento }) {
  const { historico, reanalisar, reiniciar } = useAnalise()
  const { candidato, analise, recomendacoes } = resultado
  const linkedin = obterLink(candidato, 'LinkedIn')
  const github = obterLink(candidato, 'GitHub')
  const portfolio = obterLink(candidato, 'portf')
  const certificados = candidato.certificados ?? []
  const nivelAtual = rotuloNivelAtual(candidato)
  const objetivoPrincipal = obterRotuloObjetivo(candidato)

  return (
    <div className="grid grid-cols-1 gap-5">
      <div className="rounded-xl border border-line-soft bg-canvas-raised p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <span className="rounded-full border border-[var(--color-line)] bg-canvas-elevated px-3 py-1 text-xs font-semibold uppercase tracking-wide text-[var(--color-primary-bright)]">
            Agente de carreira - relatório personalizado
          </span>
          <div className="flex flex-wrap gap-3 print:hidden">
            <ExportarPdfButton />
            <Button variant="secondary" onClick={reanalisar}>
              Recalcular análise
            </Button>
            <Button variant="ghost" onClick={reiniciar}>
              Nova análise
            </Button>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-[1fr_320px] lg:items-end">
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-muted)]">
              Relatório de {candidato.nome || 'candidato'} · gerado em {formatarDataAnalise(analise.dataAnalise)}
            </p>
            <h2 className="mt-1 font-display text-4xl font-semibold tracking-tight text-[var(--color-ink)]">
              Sua análise de carreira
            </h2>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--color-ink-soft)]">
              {analise.resumoProfissional}
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {objetivoPrincipal && (
                <span className="rounded-lg border border-primary/25 bg-primary/10 px-3 py-1.5 text-xs font-medium text-[var(--color-primary-bright)]">
                  {objetivoPrincipal}
                </span>
              )}
              <span className="rounded-lg border border-[var(--color-line)] bg-canvas-elevated px-3 py-1.5 text-xs text-[var(--color-muted)]">
                {candidato.areaInteresse.nome}
              </span>
              <span className="rounded-lg border border-[var(--color-line)] bg-canvas-elevated px-3 py-1.5 text-xs text-[var(--color-muted)]">
                Nível atual inferido: {nivelAtual}
              </span>
              <span className="rounded-lg border border-[var(--color-line)] bg-canvas-elevated px-3 py-1.5 text-xs text-[var(--color-muted)]">
                {candidato.cidade}, {candidato.estado}
              </span>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              {github && <a className="text-xs font-medium text-[var(--color-primary-bright)] hover:underline" href={github} target="_blank" rel="noreferrer">GitHub</a>}
              {linkedin && <a className="text-xs font-medium text-[var(--color-primary-bright)] hover:underline" href={linkedin} target="_blank" rel="noreferrer">LinkedIn</a>}
              {portfolio && <a className="text-xs font-medium text-[var(--color-primary-bright)] hover:underline" href={portfolio} target="_blank" rel="noreferrer">Portfolio</a>}
            </div>
          </div>

          <div className="rounded-2xl border border-[var(--color-line)] bg-[var(--color-well)]/80 p-5">
            <div className="flex items-center gap-5">
              <div>
                <p className="font-mono text-6xl font-black leading-none text-[var(--color-primary)]">
                  {analise.scoreEmpregabilidade}
                </p>
                <p className="mt-1 text-xs text-[var(--color-muted)]">Pontuação global</p>
              </div>
              <div className="flex-1">
                <p className="text-sm font-semibold text-[var(--color-ink)]">
                  {recomendacoes.length} vaga{recomendacoes.length === 1 ? '' : 's'} recomendada{recomendacoes.length === 1 ? '' : 's'}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-[var(--color-muted)]">
                  Apenas oportunidades abertas, recentes, na modalidade escolhida e coerentes com seu nível.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <PrivacyNotice />

      <section className="grid items-start gap-5 lg:grid-cols-2">
        <ReportCard title="Como o score foi montado">
          <ScoreBreakdownChart detalhes={analise.pontuacaoDetalhes} />
        </ReportCard>
        <ReportCard title="Histórico do score">
          <ScoreHistoryChart historico={historico} />
        </ReportCard>
        <ReportCard title="Benchmark da área">
          <BenchmarkCard analise={analise} area={candidato.areaInteresse.nome} />
        </ReportCard>
        <ReportCard title="Simulador e se" className="print:hidden">
          <ScoreSimulator candidato={candidato} scoreAtual={analise.scoreEmpregabilidade} />
        </ReportCard>
      </section>

      {analise.checklistPerfil && analise.checklistPerfil.length > 0 && (
        <ReportCard title="Checklist do perfil">
          <div className="grid gap-3 lg:grid-cols-2">
            {analise.checklistPerfil.map((item) => (
              <div key={item.id} className="rounded-lg bg-[var(--color-well)] p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-[var(--color-ink)]">{item.titulo}</h3>
                    <p className="mt-1 text-xs text-[var(--color-muted)]">
                      {rotuloImportanciaChecklist[item.importancia]}
                    </p>
                  </div>
                  <span className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold ${classeStatusChecklist[item.status]}`}>
                    {rotuloStatusChecklist[item.status]}
                  </span>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-[var(--color-ink-soft)]">{item.explicacao}</p>
                {item.impacto && <p className="mt-2 text-xs text-[var(--color-muted)]">{item.impacto}</p>}
              </div>
            ))}
          </div>
        </ReportCard>
      )}

      {resultado.contextoExterno?.github && (
        <ReportCard title="Análise real do GitHub">
          {(() => {
            const github = resultado.contextoExterno!.github!
            if (!github.encontrado) {
              return (
                <p className="text-sm leading-relaxed text-[var(--color-ink-soft)]">
                  {github.erro ?? 'Não foi possível analisar este perfil do GitHub agora.'}
                </p>
              )
            }
            return (
              <div className="grid gap-4 sm:grid-cols-3">
                <SmallStat label="Repositórios públicos" value={github.totalRepositoriosPublicos} />
                <SmallStat
                  label="README de perfil"
                  value={github.temReadmePerfil ? 'Sim' : 'Não encontrado'}
                />
                <SmallStat
                  label="Última atividade"
                  value={
                    github.diasDesdeUltimaAtividade === null
                      ? 'Sem dados'
                      : github.diasDesdeUltimaAtividade <= 1
                        ? 'Hoje'
                        : `Há ${github.diasDesdeUltimaAtividade} dias`
                  }
                />
                <div className="sm:col-span-3">
                  <p className="mb-1.5 text-xs text-[var(--color-muted)]">Linguagens mais usadas</p>
                  {github.linguagens.length === 0 ? (
                    <p className="text-sm text-[var(--color-muted)]">Nenhuma linguagem identificada nos repositórios públicos.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {github.linguagens.map((linguagem) => (
                        <span key={linguagem} className="rounded-full bg-[var(--color-primary-soft)] px-2.5 py-1 text-xs font-medium text-[var(--color-primary-bright)]">
                          {linguagem}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )
          })()}
          <p className="mt-3 text-xs text-[var(--color-muted)]">
            Dados obtidos em tempo real via API pública do GitHub (github.com/{resultado.contextoExterno.github.usuario || '...'}).
          </p>
        </ReportCard>
      )}

      <section className="grid items-start gap-5 lg:grid-cols-2">
        <ReportCard title="Pontos fortes">
          <ul className="grid gap-3">
            {analise.pontosFortes.map((ponto) => (
              <li key={ponto} className="rounded-lg bg-[var(--color-well)] p-3 text-sm leading-relaxed text-[var(--color-ink-soft)]">
                <span className="mr-2 font-semibold text-[var(--color-score-high)]">OK</span>
                {ponto}
              </li>
            ))}
          </ul>
        </ReportCard>
        <ReportCard title="Pontos de melhoria">
          <ul className="grid gap-3">
            {analise.pontosMelhorar.map((ponto) => (
              <li key={ponto} className="rounded-lg bg-[var(--color-well)] p-3 text-sm leading-relaxed text-[var(--color-ink-soft)]">
                <span className="mr-2 font-semibold text-[var(--color-score-mid)]">!</span>
                {ponto}
              </li>
            ))}
          </ul>
        </ReportCard>
      </section>

      <section>
        <ReportCard title="Competências faltantes">
          {analise.competenciasFaltantes.length === 0 ? (
            <p className="text-sm text-[var(--color-muted)]">Nenhuma lacuna crítica identificada.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {analise.competenciasFaltantes.map((competencia) => (
                <span key={competencia} className="rounded-full bg-[var(--color-score-mid-soft)] px-3 py-1 text-xs font-medium text-[var(--color-score-mid)]">
                  {competencia}
                </span>
              ))}
            </div>
          )}
        </ReportCard>
      </section>

      {certificados.length > 0 && (
        <ReportCard title="Certificados e cursos">
          <div className="grid gap-3 lg:grid-cols-2">
            {certificados.map((certificado) => {
              const competenciasDetectadas =
                resultado.contextoExterno?.competenciasPorCertificado?.[certificado.idCertificado] ?? []
              return (
                <div key={certificado.idCertificado} className="rounded-lg bg-[var(--color-well)] p-4">
                  <p className="text-sm font-semibold text-[var(--color-ink)]">
                    {certificado.titulo || 'Certificado sem título'}
                  </p>
                  <p className="mt-1 text-xs text-[var(--color-muted)]">
                    {certificado.instituicao || 'Instituição não informada'}
                    {certificado.cargaHoraria ? ` - ${certificado.cargaHoraria}` : ''}
                  </p>
                  {certificado.nomeArquivo && (
                    <p className="mt-2 text-xs text-[var(--color-primary-bright)]">
                      Evidência anexada: {certificado.nomeArquivo}
                    </p>
                  )}
                  {competenciasDetectadas.length > 0 && (
                    <div className="mt-2">
                      <p className="mb-1 text-[11px] text-[var(--color-muted)]">
                        Competências identificadas no conteúdo do arquivo:
                      </p>
                      <div className="flex flex-wrap gap-1">
                        {competenciasDetectadas.map((competencia) => (
                          <span key={competencia} className="rounded-full bg-[var(--color-score-high-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-score-high)]">
                            {competencia}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </ReportCard>
      )}

      <ReportCard title="Sugestões para o currículo">
        <ul className="grid gap-2">
          {analise.sugestoesCurriculo.map((sugestao) => (
            <li key={sugestao} className="text-sm leading-relaxed text-[var(--color-ink-soft)]">
              {sugestao}
            </li>
          ))}
        </ul>
      </ReportCard>
    </div>
  )
}
