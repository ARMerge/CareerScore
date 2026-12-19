import type { ResultadoProcessamento } from '../../types/models'
import { CurriculoTab } from '../../components/report/CurriculoTab'
import { AtsCompatibilityCard } from '../../components/report/AtsCompatibilityCard'
import { ReportCard } from '../../components/report/ReportCard'

export function Curriculo({ resultado }: { resultado: ResultadoProcessamento }) {
  return (
    <CurriculoTab
      resultado={resultado}
      ativa
      lateral={
        <ReportCard title="Compatibilidade com ATS">
          {resultado.atsAnalise ? (
            <AtsCompatibilityCard resultado={resultado.atsAnalise} />
          ) : (
            <p className="text-sm text-muted">Análise de ATS não disponível para este relatório.</p>
          )}
        </ReportCard>
      }
    />
  )
}
