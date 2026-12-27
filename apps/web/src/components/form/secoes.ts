import type { ComponentType } from 'react'
import type { Candidato } from '../../types/models'
import { validationService, type ErrosValidacao } from '../../services/validationService'
import type { Transformacao } from './operacoes'
import { DadosPessoaisSection } from './DadosPessoaisSection'
import { AreaInteresseSection } from './AreaInteresseSection'
import { ObjetivoProfissionalSection } from './ObjetivoProfissionalSection'
import { PreferenciasCandidaturaSection } from './PreferenciasCandidaturaSection'
import { ExperienciaSection } from './ExperienciaSection'
import { EscolaridadeSection } from './EscolaridadeSection'
import { CertificadosSection } from './CertificadosSection'
import { CompetenciasSection } from './CompetenciasSection'
import { IdiomasSection } from './IdiomasSection'
import { LinksSection } from './LinksSection'
import { CurriculoSection } from './CurriculoSection'

/** Contrato único de toda seção do formulário. */
export interface SecaoProps {
  candidato: Candidato
  onChange: (transformacao: Transformacao) => void
  erros: ErrosValidacao
}

export type AbaPerfil = 'pessoal' | 'experiencia' | 'formacao' | 'competencias' | 'links' | 'curriculo'

export interface Secao {
  id: string
  aba: AbaPerfil
  rotulo: string
  /** Título da seção dentro da aba, quando há mais de uma. */
  titulo?: string
  /** Separa da seção anterior com um divisor. */
  separada?: boolean
  componente: ComponentType<SecaoProps>
  obrigatoria: boolean
  /** Erros que impedem a análise. Só repassa as regras de validationService. */
  validar: (candidato: Candidato) => ErrosValidacao
  preenchida: (candidato: Candidato) => boolean
}

export const abasDoPerfil: { id: AbaPerfil; rotulo: string; titulo: string; descricao?: string }[] = [
  { id: 'pessoal', rotulo: 'Dados e objetivo', titulo: 'Dados pessoais e objetivo' },
  { id: 'experiencia', rotulo: 'Experiência', titulo: 'Experiência profissional', descricao: 'Conta qualquer trabalho, estágio ou voluntariado.' },
  { id: 'formacao', rotulo: 'Formação e certificados', titulo: 'Formação e certificados' },
  { id: 'competencias', rotulo: 'Competências e idiomas', titulo: 'Competências e idiomas', descricao: 'Adicione só o que você sabe fazer.' },
  { id: 'links', rotulo: 'Links', titulo: 'Links e evidências' },
  { id: 'curriculo', rotulo: 'Currículo', titulo: 'Seu currículo', descricao: 'PDF ou DOCX, até 10 MB. Necessário para a análise.' },
]

const semErros = () => ({})

/** Para adicionar uma seção ao formulário, acrescente uma entrada aqui. */
export const secoes: Secao[] = [
  {
    id: 'dados',
    aba: 'pessoal',
    rotulo: 'Dados pessoais',
    componente: DadosPessoaisSection,
    obrigatoria: true,
    validar: (c) => validationService.validarDadosPessoais(c),
    preenchida: (c) => c.nome.trim() !== '',
  },
  {
    id: 'area',
    aba: 'pessoal',
    rotulo: 'Área de interesse',
    componente: AreaInteresseSection,
    obrigatoria: true,
    validar: (c) => validationService.validarAreaInteresse(c),
    preenchida: (c) => Boolean(c.areaInteresse.nome),
  },
  {
    id: 'objetivo',
    aba: 'pessoal',
    rotulo: 'Objetivo profissional',
    separada: true,
    componente: ObjetivoProfissionalSection,
    obrigatoria: true,
    validar: (c) => validationService.validarObjetivoProfissional(c),
    preenchida: (c) => Boolean(c.objetivoProfissional.modo),
  },
  {
    id: 'preferencias',
    aba: 'pessoal',
    rotulo: 'Preferências de candidatura',
    componente: PreferenciasCandidaturaSection,
    obrigatoria: false,
    validar: semErros,
    preenchida: (c) => c.preferenciaVagasPcd !== 'prefiro_nao_informar',
  },
  {
    id: 'experiencia',
    aba: 'experiencia',
    rotulo: 'Experiência',
    componente: ExperienciaSection,
    obrigatoria: false,
    validar: semErros,
    preenchida: (c) => c.experiencias.length > 0,
  },
  {
    id: 'escolaridade',
    aba: 'formacao',
    rotulo: 'Escolaridade',
    componente: EscolaridadeSection,
    obrigatoria: false,
    validar: semErros,
    preenchida: (c) => c.escolaridades.length > 0,
  },
  {
    id: 'certificados',
    aba: 'formacao',
    rotulo: 'Certificados',
    titulo: 'Certificados e cursos',
    separada: true,
    componente: CertificadosSection,
    obrigatoria: false,
    validar: semErros,
    preenchida: (c) => c.certificados.length > 0,
  },
  {
    id: 'competencias',
    aba: 'competencias',
    rotulo: 'Competências',
    componente: CompetenciasSection,
    obrigatoria: false,
    validar: semErros,
    preenchida: (c) => c.competencias.length > 0,
  },
  {
    id: 'idiomas',
    aba: 'competencias',
    rotulo: 'Idiomas',
    titulo: 'Idiomas',
    separada: true,
    componente: IdiomasSection,
    obrigatoria: false,
    validar: semErros,
    preenchida: (c) => c.idiomas.length > 0,
  },
  {
    id: 'links',
    aba: 'links',
    rotulo: 'Links',
    componente: LinksSection,
    obrigatoria: false,
    validar: (c) => validationService.validarLinks(c.links),
    preenchida: (c) => c.links.some((link) => link.url.trim() !== ''),
  },
  {
    id: 'curriculo',
    aba: 'curriculo',
    rotulo: 'Currículo',
    componente: CurriculoSection,
    obrigatoria: true,
    validar: (c): ErrosValidacao => {
      const erro = validationService.validarCurriculo(c.curriculo?.arquivo)
      return erro ? { curriculo: erro } : {}
    },
    preenchida: (c) => Boolean(c.curriculo),
  },
]

export function errosDoPerfil(candidato: Candidato): ErrosValidacao {
  return Object.assign({}, ...secoes.map((secao) => secao.validar(candidato)))
}

/** Seções que ainda impedem a análise. */
export function secoesPendentes(candidato: Candidato): Secao[] {
  return secoes.filter((secao) => Object.keys(secao.validar(candidato)).length > 0)
}

export function situacaoDaAba(aba: AbaPerfil, candidato: Candidato): 'pendente' | 'preenchida' | 'vazia' {
  const daAba = secoes.filter((secao) => secao.aba === aba)
  if (daAba.some((secao) => Object.keys(secao.validar(candidato)).length > 0)) return 'pendente'
  return daAba.some((secao) => secao.preenchida(candidato)) ? 'preenchida' : 'vazia'
}
