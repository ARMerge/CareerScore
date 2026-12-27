import { describe, expect, it } from 'vitest'
import { criarCandidatoBase } from '../../test/fixtures'
import { adicionarCompetencia, adicionarLink } from './operacoes'
import { secoesPendentes, situacaoDaAba } from './secoes'
import { TipoCompetencia } from '../../types/enums'

const curriculo = {
  idCurriculo: 'c',
  nomeArquivo: 'cv.docx',
  formato: 'DOCX',
  dataUpload: '2026-01-01',
  arquivo: new File(['x'], 'cv.docx'),
} as ReturnType<typeof criarCandidatoBase>['curriculo']

const completo = () =>
  criarCandidatoBase({
    curriculo,
    objetivoProfissional: { modo: 'exploracao', preferenciasExploracao: { interesses: ['dados'] } },
  })

const ids = (candidato: ReturnType<typeof criarCandidatoBase>) => secoesPendentes(candidato).map((s) => s.id)

describe('seções do formulário', () => {
  it('não bloqueia um perfil completo', () => {
    expect(ids(completo())).toEqual([])
  })

  it('bloqueia pelos mesmos itens do formulário em etapas', () => {
    expect(ids({ ...completo(), nome: '' })).toEqual(['dados'])
    expect(ids({ ...completo(), curriculo: undefined })).toEqual(['curriculo'])
    expect(ids({ ...completo(), links: [{ idLink: '1', tipo: 'GitHub', url: 'abc' } as never] })).toEqual(['links'])
  })

  it('marca a aba como pendente, preenchida ou vazia', () => {
    expect(situacaoDaAba('curriculo', { ...completo(), curriculo: undefined })).toBe('pendente')
    expect(situacaoDaAba('pessoal', completo())).toBe('preenchida')
    expect(situacaoDaAba('experiencia', completo())).toBe('vazia')
  })
})

describe('operações do perfil', () => {
  it('não repete competência já informada', () => {
    const uma = adicionarCompetencia('SQL, sql', TipoCompetencia.TECNICA)(completo())
    const duas = adicionarCompetencia('Sql', TipoCompetencia.TECNICA)(uma)
    expect(duas).toBe(uma)
  })

  it('cria um link vazio', () => {
    expect(adicionarLink()(completo()).links).toHaveLength(1)
  })
})
