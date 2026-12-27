import type {
  Candidato,
  Certificado,
  Competencia,
  Curriculo,
  Escolaridade,
  ExperienciaProfissional,
  Idioma,
  LinkProfissional,
} from '../../types/models'
import { FormatoCurriculo, NivelProficiencia, StatusCurso, TipoCompetencia, TipoLink, type NomeArea } from '../../types/enums'
import { proximoTipoLinkDisponivel, substituirLink } from '../../services/linksService'
import { gerarId } from '../../utils/id'
import { separarValoresLista } from '../../utils/listas'

/** Mudança no perfil: recebe o candidato atual e devolve o próximo. */
export type Transformacao = (atual: Candidato) => Candidato

export function atualizarCampo<K extends keyof Candidato>(campo: K, valor: Candidato[K]): Transformacao {
  return (atual) => ({ ...atual, [campo]: valor })
}

export function atualizarAreaInteresse(nome: NomeArea, nomePersonalizado?: string): Transformacao {
  return (atual) => ({ ...atual, areaInteresse: { ...atual.areaInteresse, nome, nomePersonalizado } })
}

// Escolaridade
export function adicionarEscolaridade(): Transformacao {
  const nova: Escolaridade = {
    idEscolaridade: gerarId('esc'),
    instituicao: '',
    curso: '',
    nivel: '',
    tipoFormacao: undefined,
    status: StatusCurso.CURSANDO,
    dataInicio: '',
    dataFim: '',
  }
  return (atual) => ({ ...atual, escolaridades: [...atual.escolaridades, nova] })
}
export function atualizarEscolaridade(id: string, patch: Partial<Escolaridade>): Transformacao {
  return (atual) => ({
    ...atual,
    escolaridades: atual.escolaridades.map((e) => (e.idEscolaridade === id ? { ...e, ...patch } : e)),
  })
}
export function removerEscolaridade(id: string): Transformacao {
  return (atual) => ({ ...atual, escolaridades: atual.escolaridades.filter((e) => e.idEscolaridade !== id) })
}

// Experiência
export function adicionarExperiencia(): Transformacao {
  const nova: ExperienciaProfissional = {
    idExperiencia: gerarId('exp'),
    empresa: '',
    cargo: '',
    descricao: '',
    dataInicio: '',
    dataFim: '',
    empregoAtual: false,
  }
  return (atual) => ({ ...atual, experiencias: [...atual.experiencias, nova] })
}
export function atualizarExperiencia(id: string, patch: Partial<ExperienciaProfissional>): Transformacao {
  return (atual) => ({
    ...atual,
    experiencias: atual.experiencias.map((e) => (e.idExperiencia === id ? { ...e, ...patch } : e)),
  })
}
export function removerExperiencia(id: string): Transformacao {
  return (atual) => ({ ...atual, experiencias: atual.experiencias.filter((e) => e.idExperiencia !== id) })
}

// Competências
export function adicionarCompetencia(nome: string, tipo: TipoCompetencia): Transformacao {
  const nomes = separarValoresLista(nome)
  return (atual) => {
    const existentes = new Set(atual.competencias.map((c) => `${c.tipo}:${c.nome.toLowerCase()}`))
    const novas: Competencia[] = nomes
      .filter((item) => !existentes.has(`${tipo}:${item.toLowerCase()}`))
      .map((item) => ({ idCompetencia: gerarId('comp'), nome: item, tipo }))
    return novas.length ? { ...atual, competencias: [...atual.competencias, ...novas] } : atual
  }
}
export function removerCompetencia(id: string): Transformacao {
  return (atual) => ({ ...atual, competencias: atual.competencias.filter((c) => c.idCompetencia !== id) })
}

// Certificados
export function adicionarCertificado(titulo = ''): Transformacao {
  const novo: Certificado = {
    idCertificado: gerarId('cert'),
    titulo,
    instituicao: '',
    cargaHoraria: '',
    dataEmissao: '',
  }
  return (atual) => ({ ...atual, certificados: [...atual.certificados, novo] })
}
export function atualizarCertificado(id: string, patch: Partial<Certificado>): Transformacao {
  return (atual) => ({
    ...atual,
    certificados: atual.certificados.map((c) => (c.idCertificado === id ? { ...c, ...patch } : c)),
  })
}
export function removerCertificado(id: string): Transformacao {
  return (atual) => ({ ...atual, certificados: atual.certificados.filter((c) => c.idCertificado !== id) })
}
export function definirArquivoCertificado(id: string, arquivo: File): Transformacao {
  return atualizarCertificado(id, {
    nomeArquivo: arquivo.name,
    tipoArquivo: arquivo.type || arquivo.name.split('.').pop()?.toUpperCase(),
    arquivo,
  })
}
export function removerArquivoCertificado(id: string): Transformacao {
  return atualizarCertificado(id, { nomeArquivo: undefined, tipoArquivo: undefined, arquivo: undefined })
}

// Idiomas
export function adicionarIdioma(nome = ''): Transformacao {
  const novo: Idioma = { idIdioma: gerarId('idi'), nome, nivelProficiencia: NivelProficiencia.BASICO }
  return (atual) => ({ ...atual, idiomas: [...atual.idiomas, novo] })
}
export function atualizarIdioma(id: string, patch: Partial<Idioma>): Transformacao {
  return (atual) => ({ ...atual, idiomas: atual.idiomas.map((i) => (i.idIdioma === id ? { ...i, ...patch } : i)) })
}
export function removerIdioma(id: string): Transformacao {
  return (atual) => ({ ...atual, idiomas: atual.idiomas.filter((i) => i.idIdioma !== id) })
}

// Links
export function adicionarLink(): Transformacao {
  const idLink = gerarId('link')
  return (atual) => {
    const novo: LinkProfissional = { idLink, tipo: proximoTipoLinkDisponivel(atual.links) ?? TipoLink.OUTRO, url: '' }
    return { ...atual, links: [...atual.links, novo] }
  }
}
export function atualizarLink(id: string, patch: Partial<LinkProfissional>): Transformacao {
  return (atual) => ({ ...atual, links: substituirLink(atual.links, id, patch) })
}
export function removerLink(id: string): Transformacao {
  return (atual) => ({ ...atual, links: atual.links.filter((l) => l.idLink !== id) })
}

// Currículo
export function definirCurriculo(arquivo: File): Transformacao {
  const curriculo: Curriculo = {
    idCurriculo: gerarId('curr'),
    nomeArquivo: arquivo.name,
    formato: arquivo.name.toLowerCase().endsWith('.pdf') ? FormatoCurriculo.PDF : FormatoCurriculo.DOCX,
    dataUpload: new Date().toISOString(),
    arquivo,
  }
  return (atual) => ({ ...atual, curriculo })
}
export function removerCurriculo(): Transformacao {
  return (atual) => ({ ...atual, curriculo: undefined })
}
