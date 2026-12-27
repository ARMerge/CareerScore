import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import { useRef } from 'react'


export function CurriculoSection({ candidato, onChange, erros }: SecaoProps) {
  const curriculo = candidato.curriculo
  const definirCurriculo = (arquivo: File) => onChange(ops.definirCurriculo(arquivo))
  const removerCurriculo = () => onChange(ops.removerCurriculo())
  const erro = erros.curriculo
  const inputRef = useRef<HTMLInputElement>(null)

  function tratarArquivo(arquivo: File | undefined) {
    if (arquivo) definirCurriculo(arquivo)
  }

  return (
    <div className="flex flex-col gap-3">
      <button
        type="button"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault()
          tratarArquivo(e.dataTransfer.files?.[0])
        }}
        onClick={() => inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed
          px-6 py-12 text-center transition-colors hover:border-[var(--color-primary)]
          ${erro ? 'border-[var(--color-score-low)]' : 'border-[var(--color-line)]'}`}
      >
        <span className="text-sm font-medium text-[var(--color-ink)]">
          Arraste seu currículo aqui ou clique para selecionar
        </span>
        <span className="text-xs text-muted">Formatos aceitos: PDF, DOCX (até 10MB)</span>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx"
        className="hidden"
        onChange={(e) => tratarArquivo(e.target.files?.[0])}
      />

      {curriculo && (
        <div className="flex items-center justify-between rounded-lg border border-[var(--color-line)] bg-[var(--color-canvas-raised)] px-4 py-3">
          <span className="text-sm text-[var(--color-ink)]">Arquivo atual: <strong>{curriculo.nomeArquivo}</strong></span>
          <button
            onClick={removerCurriculo}
            className="text-xs font-medium text-[var(--color-score-low)] hover:underline"
          >
            Remover
          </button>
        </div>
      )}
      {erro && <span role="alert" className="text-xs text-[var(--color-score-low)]">{erro}</span>}
      <p className="text-xs text-muted">O arquivo é usado para a checagem de ATS e fica somente neste navegador. Ele não é guardado: ao recarregar a página, anexe de novo.</p>
    </div>
  )
}
