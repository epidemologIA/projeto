import { useEffect, useState } from 'react'
import { UFS } from '../config'
import { municipios, type MunicipioInfo } from '../lib/geo'
import { Campo } from './ui'

/** Selects de UF + município (municípios carregados do IBGE). */
export function SeletorLocal({
  estado,
  cidade,
  onChange,
  erros,
}: {
  estado: string
  cidade: string
  onChange: (v: { estado: string; cidade: string }) => void
  erros: Record<string, string[]>
}) {
  const [lista, setLista] = useState<MunicipioInfo[]>([])
  const [falhou, setFalhou] = useState(false)

  useEffect(() => {
    if (!estado) return setLista([])
    let ativo = true
    setFalhou(false)
    municipios(estado)
      .then((m) => ativo && setLista(m))
      .catch(() => ativo && setFalhou(true))
    return () => {
      ativo = false
    }
  }, [estado])

  return (
    <div className="grid grid-cols-[120px_1fr] gap-4">
      <Campo rotulo="Estado" erro={erros.estado}>
        <select
          className="campo"
          value={estado}
          required
          aria-invalid={!!erros.estado}
          onChange={(e) => onChange({ estado: e.target.value, cidade: '' })}
        >
          <option value="">UF</option>
          {UFS.map(([sigla, nome]) => (
            <option key={sigla} value={sigla} title={nome}>
              {sigla}
            </option>
          ))}
        </select>
      </Campo>
      <Campo rotulo="Cidade" erro={erros.cidade}>
        {falhou ? (
          <input
            className="campo"
            value={cidade}
            required
            placeholder="Nome da cidade"
            onChange={(e) => onChange({ estado, cidade: e.target.value })}
          />
        ) : (
          <select
            className="campo"
            value={cidade}
            required
            disabled={!estado}
            aria-invalid={!!erros.cidade}
            onChange={(e) => onChange({ estado, cidade: e.target.value })}
          >
            <option value="">{estado ? 'Selecione a cidade' : 'Escolha o estado primeiro'}</option>
            {lista.map((m) => (
              <option key={m.id} value={m.nome}>
                {m.nome}
              </option>
            ))}
          </select>
        )}
      </Campo>
    </div>
  )
}
