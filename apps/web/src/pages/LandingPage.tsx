import { useRef, useState } from 'react'
import { Briefcase, ChartColumn, CircleCheck } from 'lucide-react'
import { Marca } from '../components/layout/Sidebar'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { ScoreAnel } from '../components/ui/ScoreAnel'

interface LandingPageProps {
  temPerfil: boolean
  temAnalise: boolean
  onPerfil: () => void
  onAnalise: () => void
  onNovaAnalise: () => void
}

const passos = [
  ['Preencha seu perfil', 'Informe experiência, formação e competências, ou envie seu currículo.'],
  ['Veja seu score', 'Uma nota de 0 a 100, com o motivo de cada ponto.'],
  ['Compare vagas', 'Saiba onde se candidatar já e o que só monitorar.'],
  ['Siga o plano', 'Tarefas priorizadas por semana para evoluir.'],
]

const criteriosExemplo = [
  { nome: 'Cargo', valor: 88 },
  { nome: 'Senioridade', valor: 82 },
  { nome: 'Competências técnicas', valor: 54 },
]

const rotulo = 'font-mono text-xs uppercase tracking-[0.1em]'
const botao = 'inline-flex h-12 w-full cursor-pointer items-center justify-center rounded-[0.625rem] px-6 text-[0.95rem] font-semibold transition sm:w-auto'
const container = 'mx-auto max-w-[1180px] px-[1.125rem] sm:px-6'

/** Cartão ilustrativo: números fixos, identificados como exemplo. */
function CartaoExemplo() {
  const [repeticao, setRepeticao] = useState(0)
  const ultima = useRef(0)

  /** A entrada se repete só quando o mouse passa sobre o cartão, no máximo a cada 6 s. */
  function repetir() {
    const agora = Date.now()
    if (agora - ultima.current < 6000) return
    ultima.current = agora
    setRepeticao((n) => n + 1)
  }

  return (
    <div className="relative w-full max-w-[480px] justify-self-center lg:justify-self-end" onMouseEnter={repetir}>
      <span className="pointer-events-none absolute -left-5 -top-5 hidden h-10 w-10 border-l border-t border-field lg:block" />
      <span className="pointer-events-none absolute -bottom-5 -right-5 hidden h-10 w-10 border-b border-r border-field lg:block" />
      <article className="animate-float rounded-[1.375rem] border border-line bg-canvas-raised shadow-2xl" aria-label="Exemplo de análise">
        <p className={`${rotulo} flex items-center gap-2 border-b border-line-soft px-6 py-4 text-muted`}>
          <span className="h-1.5 w-1.5 rounded-full bg-score-high" aria-hidden="true" />
          Exemplo de análise
        </p>
        <div className="p-[1.125rem] sm:p-6">
          <p className={`${rotulo} text-primary`}>Vaga analisada</p>
          <h2 className="font-display mt-1.5 text-2xl font-semibold leading-tight">Assistente Administrativo</h2>
          <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-soft">
            <Briefcase className="h-4 w-4" aria-hidden="true" />
            Administração · Híbrido
          </p>

          <div className="mt-5 flex flex-col items-center gap-6 rounded-[0.875rem] border border-line-soft p-5 text-center sm:flex-row sm:text-left">
            <ScoreAnel
              valor={78}
              sufixo="%"
              legenda="DA VAGA"
              descricao="Compatibilidade de exemplo com a vaga: 78%"
              repeticao={repeticao}
              className="h-[108px] w-[108px] shrink-0"
            />
            <div>
              <strong className="flex items-center justify-center gap-2 text-sm sm:justify-start">
                <CircleCheck className="h-4 w-4 text-score-high" aria-hidden="true" />
                Alta compatibilidade
              </strong>
              <p className="mt-1.5 text-sm text-ink-soft">Você atende aos requisitos centrais.</p>
              <p className="mt-3 text-sm text-score-high">Confiança da análise: 80%</p>
            </div>
          </div>

          <p className="mt-5 flex items-center justify-between text-sm font-semibold">
            Compatibilidade por critério
            <ChartColumn className="h-4 w-4 text-muted" aria-hidden="true" />
          </p>
          {criteriosExemplo.map(({ nome, valor }) => (
            <div key={nome}>
              <p className="mb-2 mt-3.5 flex justify-between text-sm">
                <span>{nome}</span>
                <span className={valor < 60 ? 'text-score-mid' : 'text-ink-soft'}>{valor}%</span>
              </p>
              <div className="h-1 overflow-hidden rounded-full bg-line-soft">
                <div
                  key={repeticao}
                  className={`h-full origin-left animate-grow rounded-full ${valor < 60 ? 'bg-score-mid' : 'bg-primary'}`}
                  style={{ width: `${valor}%` }}
                />
              </div>
            </div>
          ))}

          <div className="mt-5 flex gap-3 border-t border-line-soft pt-5">
            <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg border border-score-mid/40 bg-score-mid-soft" aria-hidden="true">
              <span className="grid h-3.5 w-3.5 place-items-center rounded-full border-2 border-score-mid">
                <span className="h-1.5 w-1.5 rounded-full bg-score-mid" />
              </span>
            </span>
            <div>
              <p className={`${rotulo} text-score-mid`}>Lacuna prioritária</p>
              <p className="mt-0.5 text-[0.95rem] font-semibold">Praticar Excel avançado</p>
              <p className="text-sm text-ink-soft">Mostre no perfil onde você usou planilhas.</p>
            </div>
          </div>
        </div>
      </article>
    </div>
  )
}

/** Cada frase descreve o que o código faz hoje; se o envio de dados mudar, este texto muda junto. */
const textoPrivacidade = [
  [
    'Sem conta',
    'O que você preenche, seu histórico de notas e o que você marca ou edita no relatório ficam salvos neste navegador. Os arquivos de currículo e de certificados são lidos aqui mesmo: não são enviados nem salvos.',
  ],
  [
    'Busca de vagas',
    'Para buscar vagas, o site envia ao nosso servidor, quando houver: a área, um cargo (o que você busca ou um da sua experiência), o tipo de vaga (como estágio), cidade, estado e, se você escolher uma só, a modalidade. Quem marca que está explorando caminhos envia termos genéricos no lugar do cargo. O servidor consulta o serviço JSearch (OpenWeb Ninja) sem cidade e estado, e registra o texto da busca.',
  ],
  [
    'GitHub',
    'Se você informar um link do GitHub, seu navegador consulta os dados públicos desse usuário direto no GitHub.',
  ],
  [
    'Outros serviços',
    'As fontes do site são carregadas do Google Fonts, e os links externos que você abrir levam a outros sites.',
  ],
]

export function LandingPage({ temPerfil, temAnalise, onPerfil, onAnalise, onNovaAnalise }: LandingPageProps) {
  const [privacidadeAberta, setPrivacidadeAberta] = useState(false)
  const comoRef = useRef<HTMLElement>(null)

  const principal = temAnalise
    ? { texto: 'Voltar à minha análise', onClick: onAnalise }
    : { texto: temPerfil ? 'Continuar meu perfil' : 'Começar análise', onClick: onPerfil }
  const secundaria = temAnalise
    ? { texto: 'Nova análise', onClick: onNovaAnalise }
    : {
        texto: 'Ver como funciona',
        onClick: () => {
          const reduzido = window.matchMedia('(prefers-reduced-motion: reduce)').matches
          comoRef.current?.scrollIntoView({ behavior: reduzido ? 'auto' : 'smooth' })
        },
      }

  return (
    <div className="min-h-screen overflow-x-hidden bg-canvas">
      <div className="border-b border-line-soft">
        <header className={`${container} flex h-[68px] items-center gap-2.5`}>
          <Marca />
          <span className="font-display text-lg font-bold">CareerScore</span>
        </header>
      </div>

      <div className="fundo-grade border-b border-line-soft">
        <main className={`${container} grid items-center gap-10 pb-10 pt-8 lg:grid-cols-2 lg:gap-16 lg:pb-16 lg:pt-14`}>
          <div>
            <h1 className="font-display text-[2.4rem] font-medium leading-[1.04] sm:text-[clamp(2.4rem,5.4vw,4rem)]">
              Descubra o que falta para a vaga que você quer.
            </h1>
            <p className="mt-6 max-w-[27rem] text-[1.1rem] leading-relaxed text-ink-soft">
              Veja quanto seu perfil combina com a vaga, o que falta e o que fazer primeiro. Para qualquer área.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <button type="button" onClick={principal.onClick} className={`${botao} bg-primary-strong text-white hover:bg-primary-strong-hover`}>
                {principal.texto} →
              </button>
              <button type="button" onClick={secundaria.onClick} className={`${botao} hover:bg-canvas-raised`}>
                {secundaria.texto}
              </button>
            </div>
            <ul className="mt-5 flex flex-wrap gap-x-6 gap-y-2 text-sm text-ink-soft">
              {['Cerca de 5 minutos', 'Sem cadastro para começar'].map((item) => (
                <li key={item}>
                  <span className="mr-2 text-score-high" aria-hidden="true">✓</span>
                  {item}
                </li>
              ))}
            </ul>
          </div>
          <CartaoExemplo />
        </main>
      </div>

      <section ref={comoRef} className={`${container} py-14`} aria-labelledby="como-funciona">
        <h2 id="como-funciona" className={`${rotulo} text-primary`}>Como funciona</h2>
        <ol className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {passos.map(([titulo, texto], i) => (
            <li key={titulo} className="border-t-2 border-primary pt-4">
              <span className={`${rotulo} text-primary`}>0{i + 1}</span>
              <h3 className="font-display mt-2 text-[1.05rem] font-semibold">{titulo}</h3>
              <p className="mt-1.5 text-sm text-ink-soft">{texto}</p>
            </li>
          ))}
        </ol>
      </section>

      <footer className="border-t border-line-soft p-6 text-center text-xs text-muted">
        CareerScore ·{' '}
        <button type="button" onClick={() => setPrivacidadeAberta(true)} className="min-h-8 cursor-pointer underline">
          Privacidade
        </button>
      </footer>

      <ConfirmDialog
        aberto={privacidadeAberta}
        titulo="Privacidade"
        mensagem={textoPrivacidade.map(([titulo, texto]) => (
          <p key={titulo}>
            <strong className="font-semibold text-ink">{titulo}.</strong> {texto}
          </p>
        ))}
        acaoPrimaria={{ rotulo: 'Fechar', onClick: () => setPrivacidadeAberta(false) }}
        onFechar={() => setPrivacidadeAberta(false)}
      />
    </div>
  )
}
