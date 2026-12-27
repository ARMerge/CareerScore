import { Link } from 'react-router'
import { Badge } from '../../components/ui/Badge'
import { Card } from '../../components/ui/Card'
import { faixaDaNota } from '../../components/ui/faixaDaNota'
import { ScoreAnel } from '../../components/ui/ScoreAnel'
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

const tomStatusChecklist: Record<ItemChecklistPerfil['status'], 'high' | 'mid' | 'neutral'> = {
  atendido: 'high',
  pendente: 'mid',
  opcional: 'neutral',
  nao_aplicavel: 'neutral',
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

  const links = [
    { rotulo: 'GitHub', url: github },
    { rotulo: 'LinkedIn', url: linkedin },
    { rotulo: 'Portfólio', url: portfolio },
  ].filter((link) => link.url)
  const etiquetas = [
    objetivoPrincipal,
    candidato.areaInteresse.nome,
    `Nível atual inferido: ${nivelAtual}`,
    [candidato.cidade, candidato.estado].filter(Boolean).join(', '),
  ].filter(Boolean)
  const faixa = faixaDaNota(analise.scoreEmpregabilidade)
  const checklist = analise.checklistPerfil ?? []
  const obrigatorios = checklist.filter((c) => c.importancia === 'obrigatorio')

  return (
    <div className="entrada grid grid-cols-1 gap-6">
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted">
            Agente de carreira · relatório personalizado
          </p>
          <div className="flex flex-wrap gap-2 print:hidden">
            <Button variant="secondary" onClick={reanalisar}>
              Recalcular análise
            </Button>
            <ExportarPdfButton />
            <Button variant="ghost" onClick={reiniciar}>
              Nova análise
            </Button>
          </div>
        </div>

        <p className="mt-4 text-xs text-muted">
          Relatório de {candidato.nome || 'candidato'} · gerado em {formatarDataAnalise(analise.dataAnalise)}
        </p>
        <h2 className="mt-1 font-display text-2xl font-bold sm:text-3xl">Sua análise de carreira</h2>
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ink-soft">{analise.resumoProfissional}</p>
        <div className="mt-4 flex flex-wrap gap-2">
          {etiquetas.map((etiqueta) => (
            <Badge key={etiqueta}>{etiqueta}</Badge>
          ))}
        </div>
        {links.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-4 text-sm">
            {links.map((link) => (
              <a key={link.rotulo} className="text-primary-bright hover:underline" href={link.url} target="_blank" rel="noreferrer">
                {link.rotulo} ↗
              </a>
            ))}
          </div>
        )}

        <div className="mt-6 grid gap-6 border-t border-line-soft pt-6 sm:grid-cols-2">
          <div className="flex items-center gap-5">
            <ScoreAnel
              valor={analise.scoreEmpregabilidade}
              descricao={`Score ${analise.scoreEmpregabilidade} de 100`}
              legenda="de 100"
              className="size-28 shrink-0"
            />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-muted">Pontuação global</p>
              <div className="mt-2">
                <Badge tone={faixa.tom}>{faixa.rotulo}</Badge>
              </div>
              <p className="mt-2 text-sm text-ink-soft">Mostra o quanto seu perfil comprova o que as vagas pedem.</p>
            </div>
          </div>
          <div>
            <p className="font-display text-xl font-bold">
              {recomendacoes.length} vaga{recomendacoes.length === 1 ? '' : 's'} recomendada{recomendacoes.length === 1 ? '' : 's'}
            </p>
            <p className="mt-2 text-sm text-ink-soft">
              Apenas oportunidades abertas, recentes, na modalidade escolhida e coerentes com seu nível.
            </p>
            <Link to="/vagas" className="mt-3 inline-block text-sm font-semibold text-primary-bright hover:underline print:hidden">
              Ver vagas
            </Link>
          </div>
        </div>

        <PrivacyNotice />
      </Card>

      <section className="grid items-start gap-6 lg:grid-cols-12">
        <ReportCard title="Como o score foi montado" className="lg:col-span-7">
          <ScoreBreakdownChart detalhes={analise.pontuacaoDetalhes} />
        </ReportCard>
        <div className="grid gap-6 lg:col-span-5">
          <ReportCard title="Benchmark da área" className="break-inside-avoid">
            <BenchmarkCard analise={analise} area={candidato.areaInteresse.nome} />
          </ReportCard>
          <ReportCard title="Histórico do score" className="break-inside-avoid">
            <ScoreHistoryChart historico={historico} />
          </ReportCard>
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <ReportCard title="Pontos fortes" className="break-inside-avoid">
          <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
            {analise.pontosFortes.map((ponto) => (
              <li key={ponto}>{ponto}</li>
            ))}
          </ul>
        </ReportCard>
        <ReportCard title="Pontos de melhoria" className="break-inside-avoid">
          <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
            {analise.pontosMelhorar.map((ponto) => (
              <li key={ponto}>{ponto}</li>
            ))}
          </ul>
        </ReportCard>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <ReportCard title="Sugestões para o currículo" className="break-inside-avoid">
          <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
            {analise.sugestoesCurriculo.map((ponto) => (
              <li key={ponto}>{ponto}</li>
            ))}
          </ul>
        </ReportCard>
        <ReportCard title="Competências faltantes" className="break-inside-avoid">
          <div className="flex flex-wrap gap-2">
            {analise.competenciasFaltantes.length === 0 ? (
              <Badge tone="high">Nenhuma lacuna crítica identificada.</Badge>
            ) : (
              analise.competenciasFaltantes.map((competencia) => (
                <Badge key={competencia} tone="mid">
                  {competencia}
                </Badge>
              ))
            )}
          </div>
          <Link
            to="/plano"
            className="mt-4 inline-flex min-h-10 items-center rounded-lg border border-button-line px-4 py-2 text-sm font-semibold hover:border-button-line-hover hover:bg-canvas-elevated print:hidden"
          >
            Ver como desenvolver
          </Link>
        </ReportCard>
      </section>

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

      {certificados.length > 0 && (
        <ReportCard title="Certificados e cursos">
          <div>
            {certificados.map((certificado) => {
              const competenciasDetectadas =
                resultado.contextoExterno?.competenciasPorCertificado?.[certificado.idCertificado] ?? []
              return (
                <div key={certificado.idCertificado} className="border-t border-line-soft py-3">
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

      {checklist.length > 0 && (
        <ReportCard title="Checklist do perfil">
          {obrigatorios.length > 0 && (
            <p className="-mt-3 mb-3 text-xs text-muted">
              Obrigatórios: {obrigatorios.filter((c) => c.status === 'atendido').length} de {obrigatorios.length}
            </p>
          )}
          {checklist.map((item) => (
            <div key={item.id} className="border-t border-line-soft py-3">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-sm font-semibold">{item.titulo}</h3>
                {rotuloImportanciaChecklist[item.importancia] !== rotuloStatusChecklist[item.status] && (
                  <Badge>{rotuloImportanciaChecklist[item.importancia]}</Badge>
                )}
                <Badge tone={tomStatusChecklist[item.status]}>{rotuloStatusChecklist[item.status]}</Badge>
              </div>
              <p className="mt-1 text-xs leading-relaxed text-muted">{item.explicacao}</p>
              {item.impacto && <p className="mt-1 text-xs text-muted">{item.impacto}</p>}
            </div>
          ))}
        </ReportCard>
      )}

      <ReportCard title="Simulador e se" className="print:hidden">
        <ScoreSimulator candidato={candidato} scoreAtual={analise.scoreEmpregabilidade} />
      </ReportCard>
    </div>
  )
}
