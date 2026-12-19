import { Link } from 'react-router'
import { TopoPublico } from '../components/layout/TopoPublico'
import { Button } from '../components/ui/Button'
import { Input } from '../components/ui/Input'

const textos = {
  entrar: {
    titulo: 'Entrar',
    descricao: 'Acesse suas análises salvas.',
    outra: { texto: 'Quero criar uma conta', rota: '/criar-conta' },
  },
  criar: {
    titulo: 'Criar conta',
    descricao: 'Guarde suas análises e acesse de qualquer dispositivo.',
    outra: { texto: 'Já tenho conta', rota: '/entrar' },
  },
}

/**
 * Somente interface: não há `<form>`, envio, pedido ao servidor nem gravação.
 * Só aparece com a flag de `config/contas`.
 */
export function ContaPage({ modo, onContinuar }: { modo: keyof typeof textos; onContinuar: () => void }) {
  const { titulo, descricao, outra } = textos[modo]
  const criar = modo === 'criar'

  return (
    <div className="min-h-screen bg-canvas">
      <TopoPublico />
      <main className="mx-auto max-w-[420px] px-[1.125rem] py-10 sm:py-12">
        <div className="rounded-2xl border border-line-soft bg-canvas-raised p-6 sm:p-8">
          <div className="flex items-center justify-between gap-3">
            <h1 className="font-display text-[1.7rem] font-bold">{titulo}</h1>
            <span className="shrink-0 rounded-full border border-score-mid/40 bg-score-mid-soft px-3 py-1 text-xs font-semibold text-score-mid">
              Em breve
            </span>
          </div>
          <p className="mt-2 text-sm text-ink-soft">{descricao} Você também pode continuar sem conta.</p>

          <div key={modo} className="mt-5 flex flex-col gap-4">
            {criar && <Input id="conta-nome" label="Nome" type="text" autoComplete="name" />}
            <Input id="conta-email" label="E-mail" type="email" autoComplete="email" />
            <Input
              id="conta-senha"
              label="Senha"
              type="password"
              autoComplete={criar ? 'new-password' : 'current-password'}
              hint={criar ? 'Mínimo de 8 caracteres.' : undefined}
            />
          </div>

          <p id="motivo-conta" className="mt-5 text-sm text-ink-soft">
            As contas ainda não estão disponíveis. Nada do que você digitar aqui é enviado ou guardado.
          </p>
          <div className="mt-3 flex flex-col gap-2">
            <Button className="min-h-12" disabled aria-describedby="motivo-conta">
              {titulo}
            </Button>
            <Button variant="secondary" className="min-h-12" onClick={onContinuar}>
              Continuar sem conta
            </Button>
            <Link
              to={outra.rota}
              className="inline-flex min-h-10 items-center justify-center text-sm text-ink-soft underline hover:text-ink"
            >
              {outra.texto}
            </Link>
          </div>
        </div>
      </main>
    </div>
  )
}
