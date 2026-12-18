import type { ResultadoProcessamento } from '../../types/models'
import { useAnalise } from '../../hooks/useAnalise'
import { ReportCard } from '../../components/report/ReportCard'
import { SmallStat } from '../../components/report/SmallStat'
import { VagaCard } from '../../components/report/VagaCard'
import { MarketPatternChart } from '../../components/report/MarketPatternChart'
import { Button } from '../../components/ui/Button'
import { obterPlataformasRecomendadas } from '../../data/plataformasPorArea'
import { resolverAreaDoCandidato } from '../../services/areaBridgeService'
import { mensagemFallbackJSearch, mensagemFonteRealVazia } from '../../services/vagasMensagemService'
import { faixasCompatibilidade } from '../../services/faixaCompatibilidadeService'
import { rotuloNivelAtual } from '../../services/nivelAtualService'

export function Vagas({ resultado }: { resultado: ResultadoProcessamento }) {
  const { atualizarVagas } = useAnalise()
  const { candidato, recomendacoes } = resultado
  const nivelAtual = rotuloNivelAtual(candidato)
  const faixas = faixasCompatibilidade
  const toneParaClasses: Record<string, string> = {
    high: 'border-score-high/25 bg-score-high/10 text-[var(--color-score-high)]',
    primary: 'border-primary/25 bg-primary/10 text-[var(--color-primary)]',
    mid: 'border-score-mid/25 bg-score-mid/10 text-[var(--color-score-mid)]',
    low: 'border-score-low/25 bg-score-low/10 text-[var(--color-score-low)]',
  }

  const padraoMercado = resultado.padraoMercado ?? []
  const areaCandidato = resolverAreaDoCandidato(candidato)
  const plataformas = obterPlataformasRecomendadas(areaCandidato?.id)
  const temVagasDemonstracao = recomendacoes.some((r) => r.vaga.fonte.tipo === 'demonstracao')
  const temVagasReais = recomendacoes.some((r) => r.vaga.fonte.tipo === 'real')
  const meta = resultado.metaVagas
  const distribuicaoFaixas = meta?.distribuicaoFaixas ?? {
    alta80: recomendacoes.filter((r) => r.compatibilidade.compatibilidadeGeral >= 80).length,
    media60a79: recomendacoes.filter((r) => r.compatibilidade.compatibilidadeGeral >= 60 && r.compatibilidade.compatibilidadeGeral <= 79).length,
    entrada40a59: recomendacoes.filter((r) => r.compatibilidade.compatibilidadeGeral >= 40 && r.compatibilidade.compatibilidadeGeral <= 59).length,
    preparacaoAbaixo40: recomendacoes.filter((r) => r.compatibilidade.compatibilidadeGeral < 40).length,
  }
  const totalVagasEncontradas = meta?.totalVagasEncontradas ?? recomendacoes.length
  const totalVagasRecentes = meta?.totalVagasRecentes ?? recomendacoes.length
  const totalVagasElegiveis = meta?.totalVagasElegiveis ?? recomendacoes.length
  const semAltaAderencia = recomendacoes.length > 0 && distribuicaoFaixas.alta80 === 0 && distribuicaoFaixas.media60a79 === 0
  const temFaixasInferiores = distribuicaoFaixas.entrada40a59 + distribuicaoFaixas.preparacaoAbaixo40 > 0
  const fonteRealFalhou = meta?.statusFonteReal === 'falhou'
  const fonteRealVazia = meta?.statusFonteReal === 'vazia'

  return (
    <div className="grid grid-cols-1 gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--color-line)] bg-[var(--color-canvas-raised)] px-4 py-3 print:hidden">
        <div className="text-xs text-[var(--color-muted)]">
          {meta ? (
            <>
              {meta.usouFallback || temVagasDemonstracao ? (
                <span>Fonte: vagas de demonstração</span>
              ) : fonteRealFalhou ? (
                <span>Fonte real indisponível nesta consulta</span>
              ) : fonteRealVazia ? (
                <span>Fonte real: sem resultados nesta busca</span>
              ) : (
                <span>Fonte: JSearch</span>
              )}
              {' · '}
              {totalVagasEncontradas} vaga{totalVagasEncontradas === 1 ? '' : 's'} encontrada{totalVagasEncontradas === 1 ? '' : 's'}
              {' · '}
              {totalVagasRecentes} recente{totalVagasRecentes === 1 ? '' : 's'}
              {' · '}
              {totalVagasElegiveis} {totalVagasElegiveis === 1 ? 'elegível' : 'elegíveis'} sem impeditivo
              {' · '}
              80%+: {distribuicaoFaixas.alta80} · 60-79%: {distribuicaoFaixas.media60a79} · 40-59%: {distribuicaoFaixas.entrada40a59} · abaixo de 40%: {distribuicaoFaixas.preparacaoAbaixo40}
              {' · '}
              Resultados consultados em {new Date(meta.consultadoEm).toLocaleString('pt-BR')}
              {meta.deCache ? ' (em cache)' : ''}
              {temVagasReais
                ? '. Confirme disponibilidade no link original antes de se candidatar.'
                : '. Resultados de demonstracao nao devem ser usados para candidatura.'}
            </>
          ) : (
            'Buscando vagas...'
          )}
        </div>
        <Button
          variant="ghost"
          onClick={() => atualizarVagas()}
          title="Atualizar consulta novamente a fonte de vagas e pode consumir parte da cota gratuita."
        >
          Atualizar vagas
        </Button>
      </div>

      {candidato.objetivoProfissional.modo === 'exploracao' && (
        <div className="rounded-xl border border-[var(--color-line)] bg-[var(--color-canvas-raised)] px-4 py-3 text-sm leading-relaxed text-[var(--color-muted)]">
          Como você ainda não definiu um objetivo profissional, estas recomendações são mais amplas. Escolher uma área ou cargo aumentará a precisão.
        </div>
      )}

      {fonteRealFalhou && (
        <div className="rounded-xl border border-score-low/25 bg-score-low/10 px-4 py-3 text-sm text-[var(--color-score-low)]">
          {mensagemFallbackJSearch(meta?.codigosErro ?? [], temVagasDemonstracao)}
        </div>
      )}

      {fonteRealVazia && (
        <div className="rounded-xl border border-[var(--color-line)] bg-[var(--color-canvas-raised)] px-4 py-3 text-sm text-[var(--color-ink-soft)]">
          {mensagemFonteRealVazia()}
        </div>
      )}

      {temVagasDemonstracao && (
        <div className="rounded-xl border border-score-mid/25 bg-score-mid/10 px-4 py-3 text-sm text-[var(--color-score-mid)]">
          <strong>Vagas de demonstração:</strong>{' '}
          {fonteRealVazia
            ? 'a fonte real respondeu, mas não encontrou vagas para os filtros atuais; as vagas abaixo servem apenas para validar a análise de compatibilidade, não para candidatura real.'
            : fonteRealFalhou
              ? 'a fonte real não pôde ser consultada nesta tentativa; as vagas abaixo servem apenas para validar a análise de compatibilidade, não para candidatura real.'
              : 'nenhuma fonte real de vagas está conectada ainda; as vagas abaixo servem para validar a análise de compatibilidade, não para candidatura real.'}
        </div>
      )}

      {semAltaAderencia && temFaixasInferiores && (
        <div className="rounded-xl border border-score-mid/25 bg-score-mid/10 px-4 py-3 text-sm leading-relaxed text-[var(--color-score-mid)]">
          Encontramos {recomendacoes.length} oportunidade{recomendacoes.length === 1 ? '' : 's'}, mas nenhuma atingiu alta aderência nesta consulta. Veja abaixo as opções que podem servir como porta de entrada ou exigir preparação.
        </div>
      )}

      {recomendacoes.length === 0 && (
        <ReportCard title="Nenhuma vaga disponível para esta consulta">
          <p className="text-sm leading-relaxed text-[var(--color-ink-soft)]">
            {totalVagasEncontradas === 0
              ? 'A fonte de vagas não retornou oportunidades para os filtros atuais nesta consulta.'
              : totalVagasRecentes === 0
                ? `${totalVagasEncontradas} ${totalVagasEncontradas === 1 ? 'vaga foi encontrada' : 'vagas foram encontradas'}, mas nenhuma é recente (últimos 45 dias).`
                : `${totalVagasRecentes} ${totalVagasRecentes === 1 ? 'vaga recente foi avaliada' : 'vagas recentes foram avaliadas'}, mas todas tinham algum impeditivo real (localização, licença, idioma ou formação obrigatória ausente).`}
          </p>
        </ReportCard>
      )}

      {faixas.map((faixa) => {
        const vagasDaFaixa = recomendacoes.filter(
          (r) => r.compatibilidade.compatibilidadeGeral >= faixa.min && r.compatibilidade.compatibilidadeGeral <= faixa.max,
        )
        if (recomendacoes.length === 0) return null
        if (vagasDaFaixa.length === 0) return null
        const usaTituloDemo = !temVagasReais && temVagasDemonstracao

        return (
          <div key={faixa.chave} className="grid gap-3">
            <div className={`rounded-xl border px-4 py-3 text-sm ${toneParaClasses[faixa.tone]}`}>
              <strong>{usaTituloDemo ? faixa.tituloDemo : faixa.tituloReal}:</strong>{' '}
              {usaTituloDemo ? faixa.descricaoDemo : faixa.descricaoReal}
            </div>
            {vagasDaFaixa.map((recomendacao) => <VagaCard key={recomendacao.vaga.id} recomendacao={recomendacao} />)}
          </div>
        )
      })}

      <ReportCard title="Onde monitorar vagas agora">
        <div className="flex flex-col gap-2">
          {plataformas.map((plataforma) => (
            <div key={plataforma.nome} className="rounded-lg bg-[var(--color-well)] p-3">
              {plataforma.url ? (
                <a
                  href={plataforma.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-sm font-semibold text-[var(--color-primary)] hover:underline"
                >
                  {plataforma.nome} ↗
                </a>
              ) : (
                <p className="text-sm font-semibold text-[var(--color-ink)]">{plataforma.nome}</p>
              )}
              <p className="mt-0.5 text-xs text-[var(--color-muted)]">{plataforma.nota}</p>
            </div>
          ))}
        </div>
      </ReportCard>

      <ReportCard title="Padrões do mercado para seu perfil">
        <MarketPatternChart itens={padraoMercado} />
      </ReportCard>


      <ReportCard title="Resumo dos filtros usados">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <SmallStat label="Recência" value="Até 45 dias" />
          <SmallStat label="Modalidade" value={candidato.modalidadesPreferidas.join(', ') || 'Sem preferência informada'} />
          <SmallStat label="Nível" value={nivelAtual} />
          <SmallStat label="Área considerada" value={areaCandidato?.nome ?? 'Não identificada'} />
        </div>
      </ReportCard>
    </div>
  )
}
