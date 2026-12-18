import { useEffect, useState } from 'react'
import type { Candidato } from '../types/models'
import { NomeArea, Modalidade } from '../types/enums'
import { gerarId } from '../utils/id'
import { draftService } from '../services/draftService'
import { objetivoProfissionalPadrao } from '../services/objetivoProfissionalService'

function candidatoVazio(): Candidato {
  return {
    idCandidato: gerarId('cand'),
    nome: '',
    email: '',
    telefone: '',
    cidade: '',
    estado: '',
    areaInteresse: { idArea: gerarId('area'), nome: NomeArea.TECNOLOGIA_DADOS },
    objetivoProfissional: objetivoProfissionalPadrao,
    modalidadesPreferidas: [Modalidade.REMOTO, Modalidade.HIBRIDO, Modalidade.PRESENCIAL],
    modalidadePreferida: undefined,
    disponibilidadeMudanca: 'prefiro_nao_informar',
    preferenciaVagasPcd: 'prefiro_nao_informar',
    escolaridades: [],
    experiencias: [],
    competencias: [],
    certificados: [],
    idiomas: [],
    links: [],
    curriculo: undefined,
  }
}

export function useCandidatoForm() {
  const [candidato, setCandidato] = useState<Candidato>(() => draftService.carregar(candidatoVazio()))

  useEffect(() => {
    try {
      draftService.salvar(candidato)
    } catch {
      // armazenamento indisponível: o perfil vale só nesta visita
    }
  }, [candidato])

  /** Aplica uma mudança; as transformações ficam em components/form/operacoes.ts. */
  const atualizar = (transformacao: (atual: Candidato) => Candidato) => setCandidato(transformacao)

  function limparRascunho() {
    draftService.limpar()
    setCandidato(candidatoVazio())
  }

  return { candidato, atualizar, limparRascunho }
}

export type UseCandidatoFormReturn = ReturnType<typeof useCandidatoForm>
