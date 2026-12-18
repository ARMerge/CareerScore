import type { ResultadoProcessamento } from '../../types/models'
import { CurriculoTab } from '../../components/report/CurriculoTab'
import { AtsCompatibilityCard } from '../../components/report/AtsCompatibilityCard'
import { ReportCard } from '../../components/report/ReportCard'

export function Curriculo({ resultado }: { resultado: ResultadoProcessamento }) {
  return (
    <div className="grid grid-cols-1 gap-5">
      <CurriculoTab resultado={resultado} ativa />
      <div className="fora-do-curriculo">
        <ReportCard title="Compatibilidade com ATS">
          {resultado.atsAnalise ? (
            <AtsCompatibilityCard resultado={resultado.atsAnalise} />
          ) : (
            <p className="text-sm text-[var(--color-muted)]">Análise de ATS não disponível para este relatório.</p>
          )}
        </ReportCard>
      </div>
    </div>
  )
}
