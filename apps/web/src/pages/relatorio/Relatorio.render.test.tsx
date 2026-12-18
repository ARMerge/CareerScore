import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { RelatorioLayout } from './RelatorioLayout'
import { AnaliseProvider } from '../../hooks/AnaliseProvider'
import { PerfilProvider } from '../../hooks/PerfilProvider'
import { criarCandidatoBase, criarVagaBase } from '../../test/fixtures'
import { NivelExperiencia } from '../../types/enums'
import { analysisService } from '../../services/analysisService'
import type { ResultadoProcessamento } from '../../types/models'
import type { VagaRecomendada } from '../../types/compatibilidade'

function criarRecomendacaoDemonstracao(): VagaRecomendada {
  return {
    vaga: criarVagaBase({
      id: 'mock-1',
      urlOriginal: 'https://example.test/vaga-demo',
      fonte: { id: 'mock', nome: 'Vagas de demonstração', tipo: 'demonstracao' },
    }),
    compatibilidade: {
      vagaId: 'mock-1',
      compatibilidadeGeral: 72,
      dimensoes: [],
      confiabilidade: {
        percentual: 80,
        dimensoesAvaliadas: 1,
        totalDimensoes: 1,
        dimensoesSemDados: [],
        resumo: 'Compatibilidade de teste.',
      },
      competenciasTransferiveis: [],
      experienciasAnteriores: [],
      impeditivos: [],
      recomendacaoCandidatura: 'recomendada_com_ressalvas',
      motivosRecomendacao: ['Vaga útil para validar compatibilidade.'],
    },
  }
}

function criarRecomendacaoComCompatibilidade(id: string, compatibilidadeGeral: number): VagaRecomendada {
  return {
    vaga: criarVagaBase({
      id,
      titulo: `Vaga ${id}`,
      senioridadeInformada: false,
      senioridade: undefined,
    }),
    compatibilidade: {
      vagaId: id,
      compatibilidadeGeral,
      dimensoes: [
        {
          chave: 'senioridade',
          nome: 'Senioridade',
          pesoOriginal: 10,
          pesoAplicado: 10,
          avaliada: false,
          confianca: 0,
          justificativa: 'A empresa não informou a senioridade. Confirme antes de se candidatar.',
          evidencias: [],
          requisitosAtendidos: [],
          requisitosParciais: [],
          requisitosAusentes: [],
          acoesRecomendadas: [],
        },
      ],
      confiabilidade: {
        percentual: 45,
        dimensoesAvaliadas: 1,
        totalDimensoes: 3,
        dimensoesSemDados: ['Senioridade'],
        resumo: 'Poucos dados fornecidos pela empresa.',
      },
      competenciasTransferiveis: [],
      experienciasAnteriores: [],
      impeditivos: [],
      recomendacaoCandidatura: compatibilidadeGeral >= 40 ? 'avaliar_com_cuidado' : 'nao_recomendada',
      motivosRecomendacao: ['aderência baixa aos requisitos identificados'],
    },
  }
}

function renderizar(resultado: ResultadoProcessamento | null, rota = '/analise') {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[rota]}>
      <PerfilProvider>
        <AnaliseProvider resultadoInicial={resultado}>
          <RelatorioLayout />
        </AnaliseProvider>
      </PerfilProvider>
    </MemoryRouter>,
  )
}

describe('telas do relatório', () => {
  it('mantém todo o conteúdo que existia nas abas', () => {
    const candidato = criarCandidatoBase()
    const resultado: ResultadoProcessamento = {
      candidato,
      analise: analysisService.gerarAnalise(candidato),
      recomendacoes: [criarRecomendacaoDemonstracao()],
    }
    const html = renderizar(resultado)
    for (const trecho of [
      'Modo sem login', 'Como o score foi montado', 'Histórico do score', 'Benchmark da área', 'Simulador e se',
      'Checklist do perfil', 'Pontos fortes', 'Pontos de melhoria', 'Competências faltantes', 'Sugestões para o currículo',
      'Compatibilidade com ATS', 'Currículo otimizado não disponível', 'Onde monitorar vagas agora',
      'Padrões do mercado para seu perfil', 'Resumo dos filtros usados', 'Plano de ação com progresso',
      'Recursos para desenvolver o que falta', 'Prioridade prática',
    ]) {
      expect(html).toContain(trecho)
    }
  })

  it('mostra só a tela da rota atual e mantém as outras no DOM para impressão', () => {
    const candidato = criarCandidatoBase()
    const resultado: ResultadoProcessamento = { candidato, analise: analysisService.gerarAnalise(candidato), recomendacoes: [] }
    const html = renderizar(resultado, '/vagas')
    expect(html).toMatch(/data-tela="vagas" data-active="true"/)
    expect(html).toMatch(/data-tela="analise" data-active="false"/)
    expect(html).toMatch(/curriculo-tab[^>]*data-tela="curriculo"/)
  })

  it('pede o perfil quando ainda não há análise', () => {
    const html = renderizar(null)
    expect(html).toContain('Complete seu perfil primeiro')
    expect(html).not.toContain('Checklist do perfil')
  })

  it('renderiza relatorio com dados antigos que ainda possuem nivelExperiencia', () => {
    const candidato = criarCandidatoBase({ nivelExperiencia: NivelExperiencia.JUNIOR })
    const resultado: ResultadoProcessamento = {
      candidato,
      analise: analysisService.gerarAnalise(candidato),
      recomendacoes: [],
      metaVagas: {
        fontesComFalha: [],
        codigosErro: [],
        usouFallback: false,
        deCache: false,
        consultadoEm: new Date().toISOString(),
        totalVagasEncontradas: 0,
        totalVagasRecentes: 0,
        statusFonteReal: 'vazia',
      },
    }

    const html = renderizar(resultado)

    expect(html).toContain('Sua análise de carreira')
    expect(html).toContain('Checklist do perfil')
    expect(html).toContain('Exportar PDF')
  })

  it('diferencia fonte real vazia de fonte não configurada quando mostra vagas de demonstração', () => {
    const candidato = criarCandidatoBase()
    const resultado: ResultadoProcessamento = {
      candidato,
      analise: analysisService.gerarAnalise(candidato),
      recomendacoes: [criarRecomendacaoDemonstracao()],
      metaVagas: {
        fontesComFalha: [],
        codigosErro: [],
        usouFallback: true,
        deCache: false,
        consultadoEm: new Date().toISOString(),
        totalVagasEncontradas: 1,
        totalVagasRecentes: 1,
        statusFonteReal: 'vazia',
      },
    }

    const html = renderizar(resultado)

    expect(html).toContain('Fonte: vagas de demonstração')
    expect(html).toContain('A fonte real respondeu, mas não encontrou vagas para esta busca')
    expect(html).toContain('a fonte real respondeu, mas não encontrou vagas para os filtros atuais')
    expect(html).not.toContain('nenhuma fonte real de vagas está conectada ainda')
    expect(html).not.toContain('Ver vaga')
    expect(html).not.toContain('Candidatar agora')
  })

  it('mostra cinco vagas em faixas inferiores sem sugerir zero resultados nas faixas superiores', () => {
    const candidato = criarCandidatoBase({
      nivelExperiencia: NivelExperiencia.JUNIOR,
      objetivoProfissional: {
        modo: 'definido',
        opcoes: [{
          id: 'obj-1',
          cargoOuArea: 'Desenvolvedor Front-end',
          nivelAlvo: 'Estágio',
          tiposContratoAceitos: [],
          modalidadesAceitas: [],
        }],
      },
    })
    const recomendacoes = [
      criarRecomendacaoComCompatibilidade('entrada-1', 58),
      criarRecomendacaoComCompatibilidade('entrada-2', 52),
      criarRecomendacaoComCompatibilidade('entrada-3', 41),
      criarRecomendacaoComCompatibilidade('preparo-1', 38),
      criarRecomendacaoComCompatibilidade('preparo-2', 28),
    ]
    const resultado: ResultadoProcessamento = {
      candidato,
      analise: analysisService.gerarAnalise(candidato),
      recomendacoes,
      metaVagas: {
        fontesComFalha: [],
        codigosErro: [],
        usouFallback: false,
        deCache: false,
        consultadoEm: new Date().toISOString(),
        totalVagasRetornadas: 5,
        totalVagasEncontradas: 5,
        totalVagasRecentes: 5,
        totalVagasElegiveis: 5,
        distribuicaoFaixas: {
          alta80: 0,
          media60a79: 0,
          entrada40a59: 3,
          preparacaoAbaixo40: 2,
        },
        statusFonteReal: 'com_vagas',
      },
    }

    const html = renderizar(resultado)

    expect(html).toContain('5 vagas recomendadas')
    expect(html).toContain('Encontramos 5 oportunidades, mas nenhuma atingiu alta aderência')
    expect(html).toContain('Objetivo: Estágio em Desenvolvedor Front-end')
    expect(html).toContain('Nível atual inferido:')
    expect(html).toContain('80%+: 0')
    expect(html).toContain('60-79%: 0')
    expect(html).toContain('40-59%: 3')
    expect(html).toContain('abaixo de 40%: 2')
    expect(html).not.toContain('Nenhuma vaga nesta faixa ainda')
    expect(html).toContain('Pode ser uma porta de entrada')
    expect(html).toContain('Ainda exige preparação')
  })
})
