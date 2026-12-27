import type { SecaoProps } from './secoes'
import * as ops from './operacoes'
import { NomeArea } from '../../types/enums'
import { Select } from '../ui/Select'
import { Input } from '../ui/Input'


const opcoes = Object.values(NomeArea).map((v) => ({ value: v, label: v }))

export function AreaInteresseSection({ candidato, onChange, erros }: SecaoProps) {
  const atualizarAreaInteresse = (nome: NomeArea, nomePersonalizado?: string) =>
    onChange(ops.atualizarAreaInteresse(nome, nomePersonalizado))
  const isOutro = candidato.areaInteresse.nome === NomeArea.OUTRO
  return (
    <div className="grid gap-5 sm:grid-cols-2">
      <Select
        id="areaInteresse"
        label="Área de interesse"
        options={opcoes}
        value={candidato.areaInteresse.nome}
        onChange={(e) => atualizarAreaInteresse(e.target.value as NomeArea, candidato.areaInteresse.nomePersonalizado)}
        error={erros.areaInteresse}
      />
      {isOutro && (
        <Input
          id="areaInteressePersonalizada"
          label="Descreva sua área"
          placeholder="Ex: Educação, Direito..."
          value={candidato.areaInteresse.nomePersonalizado ?? ''}
          onChange={(e) => atualizarAreaInteresse(NomeArea.OUTRO, e.target.value)}
          error={erros.areaInteressePersonalizada}
        />
      )}
    </div>
  )
}
