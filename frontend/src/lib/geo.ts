/** Malhas e nomes de estados/municípios a partir da API pública do IBGE (com cache em memória). */
import type { FeatureCollection, Geometry } from 'geojson'

const IBGE = 'https://servicodados.ibge.gov.br/api'

export type Malha = FeatureCollection<Geometry, { codarea: string }>

export interface EstadoInfo {
  id: number
  sigla: string
  nome: string
  regiao: { nome: string }
}
export interface MunicipioInfo {
  id: number
  nome: string
}

const cache = new Map<string, Promise<unknown>>()

function obter<T>(url: string): Promise<T> {
  if (!cache.has(url)) {
    const p = fetch(url).then((r) => {
      if (!r.ok) throw new Error(`IBGE respondeu ${r.status}`)
      return r.json()
    })
    p.catch(() => cache.delete(url))
    cache.set(url, p)
  }
  return cache.get(url) as Promise<T>
}

const GEO = 'formato=application/vnd.geo+json&qualidade=minima'

/** Contorno do país (usado para mascarar o resto do mundo). */
export const malhaBrasil = () => obter<Malha>(`${IBGE}/v3/malhas/paises/BR?${GEO}`)

export const malhaEstados = () =>
  obter<Malha>(`${IBGE}/v3/malhas/paises/BR?${GEO}&intrarregiao=UF`)

export const malhaMunicipios = (uf: string) =>
  obter<Malha>(`${IBGE}/v3/malhas/estados/${uf}?${GEO}&intrarregiao=municipio`)

export const estados = () => obter<EstadoInfo[]>(`${IBGE}/v1/localidades/estados?orderBy=nome`)

export const municipios = (uf: string) =>
  obter<MunicipioInfo[]>(`${IBGE}/v1/localidades/estados/${uf}/municipios?orderBy=nome`)
