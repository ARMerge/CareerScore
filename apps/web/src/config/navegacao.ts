import type { ComponentType } from 'react'
import { Briefcase, ChartColumn, Compass, FileText, LayoutGrid, UserCheck, type LucideIcon } from 'lucide-react'
import type { ResultadoProcessamento } from '../types/models'
import { Analise } from '../pages/relatorio/Analise'
import { Vagas } from '../pages/relatorio/Vagas'
import { Plano } from '../pages/relatorio/Plano'
import { Curriculo } from '../pages/relatorio/Curriculo'

export interface ItemNavegacao {
  id: 'inicio' | 'perfil' | 'analise' | 'vagas' | 'plano' | 'curriculo'
  rotulo: string
  grupo: 'Começo' | 'Seu perfil' | 'Análise e oportunidades'
  rota: string
  icone: LucideIcon
  /** Só nas telas do relatório. */
  componente?: ComponentType<{ resultado: ResultadoProcessamento }>
  bloqueadoAte?: 'analise'
  /** Mantém a tela na impressão "somente currículo". */
  somenteCurriculo?: boolean
  /** Sugestão de próximo passo no rodapé da tela. */
  proximo?: { rota: string; rotulo: string; texto: string }
}

/** Menu e telas do relatório. Para adicionar uma tela, acrescente uma entrada aqui. */
export const itensNavegacao: ItemNavegacao[] = [
  {
    id: 'inicio',
    rotulo: 'Início',
    grupo: 'Começo',
    rota: '/inicio',
    icone: LayoutGrid,
    proximo: { rota: '/analise', rotulo: 'Ver minha análise', texto: 'Entenda como o score foi montado.' },
  },
  { id: 'perfil', rotulo: 'Meu perfil', grupo: 'Seu perfil', rota: '/perfil', icone: UserCheck },
  {
    id: 'analise',
    rotulo: 'Minha análise',
    grupo: 'Análise e oportunidades',
    rota: '/analise',
    icone: ChartColumn,
    componente: Analise,
    bloqueadoAte: 'analise',
    proximo: { rota: '/vagas', rotulo: 'Ver vagas compatíveis', texto: 'Veja onde se candidatar e o que ainda monitorar.' },
  },
  {
    id: 'vagas',
    rotulo: 'Vagas',
    grupo: 'Análise e oportunidades',
    rota: '/vagas',
    icone: Briefcase,
    componente: Vagas,
    bloqueadoAte: 'analise',
    proximo: { rota: '/plano', rotulo: 'Ver plano de ação', texto: 'Transforme as lacunas em tarefas por prazo.' },
  },
  {
    id: 'plano',
    rotulo: 'Plano de ação',
    grupo: 'Análise e oportunidades',
    rota: '/plano',
    icone: Compass,
    componente: Plano,
    bloqueadoAte: 'analise',
    proximo: { rota: '/curriculo', rotulo: 'Montar currículo ATS', texto: 'Gere um currículo a partir dos dados informados.' },
  },
  {
    id: 'curriculo',
    rotulo: 'Currículo',
    grupo: 'Análise e oportunidades',
    rota: '/curriculo',
    icone: FileText,
    componente: Curriculo,
    bloqueadoAte: 'analise',
    somenteCurriculo: true,
  },
]
