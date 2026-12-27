import { Link } from 'react-router'
import { useAnalise } from '../hooks/useAnalise'
import { usePerfil } from '../hooks/usePerfil'
import { usePlanoConcluidas } from '../hooks/usePlanoConcluidas'
import { secoesPendentes } from '../components/form/secoes'
import { PedirPerfil } from '../components/PedirPerfil'
import { Badge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { ScoreAnel } from '../components/ui/ScoreAnel'
import { tomDaNota } from '../components/ui/tomDaNota'
import type { ResultadoProcessamento } from '../types/models'

const sobretitulo = 'text-xs font-semibold uppercase tracking-wider text-muted'
const botao = 'inline-flex min-h-10 items-center rounded-lg px-4 py-2 text-sm font-semibold transition duration-150 hover:-translate-y-px active:translate-y-0 active:scale-[0.97]'
const botaoPrimario = `${botao} bg-primary-strong text-white hover:bg-primary-strong-hover`
const botaoSecundario = `${botao} border border-button-line text-ink hover:border-button-line-hover hover:bg-canvas-elevated`
const botaoDiscreto = `${botao} text-ink-soft hover:bg-canvas-elevated hover:text-ink`

function ProximoPasso({ resultado }: { resultado: ResultadoProcessamento }) {
  const { concluidas } = usePlanoConcluidas(resultado.analise.idAnalise)
  const tarefa = resultado.analise.planoAcao.find((t) => !concluidas[t.idPlano])

  return (
    <Card className="lg:col-span-7">
      {tarefa ? (
        <>
          <p className={sobretitulo}>Seu próximo passo</p>
          <h2 className="mt-2 font-display text-xl font-bold">{tarefa.titulo}</h2>
          <p className="mt-2 text-sm text-ink-soft">{tarefa.descricao}</p>
          <Link to="/plano" className={`${botaoPrimario} mt-4`}>
            Ver no plano de ação
          </Link>
        </>
      ) : (
        <p className="text-sm">Todas as tarefas foram concluídas. Recalcule a análise para ver o novo resultado.</p>
      )}
    </Card>
  )
}

function ResumoDaAnalise({ resultado }: { resultado: ResultadoProcessamento }) {
  const nota = resultado.analise.scoreEmpregabilidade
  const vagas = [...resultado.recomendacoes]
    .sort((a, b) => b.compatibilidade.compatibilidadeGeral - a.compatibilidade.compatibilidadeGeral)
    .slice(0, 3)

  return (
    <div className="entrada">
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <div className="flex items-center gap-5">
            <ScoreAnel valor={nota} descricao={`Score ${nota} de 100`} legenda="de 100" className="size-28 shrink-0" />
            <div>
              <p className={sobretitulo}>Pontuação global</p>
              <p className="mt-2 text-sm text-ink-soft">Mostra o quanto seu perfil comprova o que as vagas pedem.</p>
              <Link to="/analise" className={`${botaoDiscreto} mt-3 -ml-4`}>
                Entender meu score
              </Link>
            </div>
          </div>
        </Card>
        <ProximoPasso resultado={resultado} />
      </div>

      <Card>
        <h2 className="mb-4 font-display text-lg font-bold">Vagas que mais combinam</h2>
        {vagas.length === 0 && <p className="text-sm text-ink-soft">Nenhuma vaga disponível para esta consulta.</p>}
        {vagas.map(({ vaga, compatibilidade }) => (
          <div key={vaga.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-line-soft py-3">
            <div>
              <p className="text-sm font-semibold">{vaga.titulo}</p>
              <p className="text-xs text-muted">
                {[vaga.empresa, vaga.modalidade].filter(Boolean).join(' · ')}
              </p>
            </div>
            <div className="flex items-center gap-2">
              {vaga.fonte.tipo === 'demonstracao' && <Badge>Demonstração</Badge>}
              <Badge tone={tomDaNota(compatibilidade.compatibilidadeGeral)}>
                {compatibilidade.compatibilidadeGeral}% compatível
              </Badge>
            </div>
          </div>
        ))}
        <Link to="/vagas" className={`${botaoSecundario} mt-3`}>
          Ver todas as vagas
        </Link>
      </Card>
    </div>
  )
}

export function InicioPage() {
  const { resultado } = useAnalise()
  const { candidato } = usePerfil()
  const pendentes = secoesPendentes(candidato).length
  const passos = [
    {
      titulo: 'Preencha seu perfil',
      texto: pendentes ? `Itens obrigatórios pendentes: ${pendentes}` : 'Itens obrigatórios atendidos',
      rota: '/perfil',
      concluido: pendentes === 0,
    },
    { titulo: 'Veja sua análise', texto: 'Entenda seu score e as lacunas', rota: '/analise', concluido: resultado !== null },
    { titulo: 'Siga o plano e candidate-se', texto: 'Uma tarefa de cada vez', rota: '/plano', concluido: false },
  ]

  return (
    <div className="entrada grid grid-cols-1 gap-6">
      <ol className="grid gap-3 md:grid-cols-3">
        {passos.map((passo, i) => (
          <li key={passo.titulo}>
            <Link
              to={passo.rota}
              className="block h-full rounded-xl border border-line-soft bg-canvas-raised p-4 transition-colors hover:border-primary"
            >
              <span className="text-xs text-muted">
                Passo {i + 1}
                {passo.concluido && ' · concluído ✓'}
              </span>
              <span className="mt-1 block text-sm font-semibold">{passo.titulo}</span>
              <span className="mt-1 block text-xs text-muted">{passo.texto}</span>
            </Link>
          </li>
        ))}
      </ol>
      {resultado ? <ResumoDaAnalise resultado={resultado} /> : <PedirPerfil />}
    </div>
  )
}
