/** Cliente da API Flask (servida em /api pelo proxy do Vite ou do nginx). */

export class ApiError extends Error {
  status: number
  errors: Record<string, string[]>

  constructor(status: number, message: string, errors: Record<string, string[]> = {}) {
    super(message)
    this.status = status
    this.errors = errors
  }
}

async function req<T>(method: string, path: string, body?: unknown): Promise<T> {
  let resp: Response
  try {
    resp = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'Não foi possível conectar ao servidor.')
  }
  if (resp.status === 204) return undefined as T
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok) {
    const msg =
      resp.status === 404
        ? 'Cadastro não encontrado.'
        : resp.status === 409
          ? 'Já existe um cadastro com esses dados.'
          : (data.message ?? 'Erro inesperado.')
    throw new ApiError(resp.status, msg, normalizarErros(data.errors))
  }
  return data as T
}

function normalizarErros(errors: unknown): Record<string, string[]> {
  if (!errors || typeof errors !== 'object') return {}
  return Object.fromEntries(
    Object.entries(errors).map(([k, v]) => [k, Array.isArray(v) ? v.map(String) : [String(v)]]),
  )
}

export interface Pagina<T> {
  itens: T[]
  pagina: number
  por_pagina: number
  total: number
  paginas: number
}

export interface Localizacao {
  cidade: string
  estado: string
  macro_regiao?: string | null
}

export interface Usuario extends Localizacao {
  numero: string
  nome: string
  criado_em?: string
}

export interface Farmacia extends Localizacao {
  cnpj: string
  nome: string
  email: string
  criado_em?: string
}

export interface Item {
  id: number
  nome: string
}
export interface DoencaDetalhe extends Item {
  medicamentos: Item[]
}

const enc = encodeURIComponent

export const api = {
  usuarios: {
    criar: (u: Usuario) => req<Usuario>('POST', '/usuarios', u),
    obter: (numero: string) => req<Usuario>('GET', `/usuarios/${enc(numero)}`),
    atualizar: (numero: string, dados: Partial<Usuario>) =>
      req<Usuario>('PATCH', `/usuarios/${enc(numero)}`, dados),
    remover: (numero: string) => req<void>('DELETE', `/usuarios/${enc(numero)}`),
  },
  farmacias: {
    criar: (f: Farmacia) => req<Farmacia>('POST', '/farmacias', f),
    obter: (cnpj: string) => req<Farmacia>('GET', `/farmacias/${somenteDigitos(cnpj)}`),
    atualizar: (cnpj: string, dados: Partial<Farmacia>) =>
      req<Farmacia>('PATCH', `/farmacias/${somenteDigitos(cnpj)}`, dados),
    remover: (cnpj: string) => req<void>('DELETE', `/farmacias/${somenteDigitos(cnpj)}`),
  },
  doencas: {
    listar: () => req<Pagina<Item>>('GET', '/doencas?per_page=100'),
    obter: (id: number) => req<DoencaDetalhe>('GET', `/doencas/${id}`),
    criar: (nome: string) => req<Item>('POST', '/doencas', { nome }),
    renomear: (id: number, nome: string) => req<Item>('PUT', `/doencas/${id}`, { nome }),
    remover: (id: number) => req<void>('DELETE', `/doencas/${id}`),
    associar: (id: number, medId: number) =>
      req<DoencaDetalhe>('PUT', `/doencas/${id}/medicamentos/${medId}`),
    desassociar: (id: number, medId: number) =>
      req<void>('DELETE', `/doencas/${id}/medicamentos/${medId}`),
  },
  medicamentos: {
    listar: () => req<Pagina<Item>>('GET', '/medicamentos?per_page=100'),
    criar: (nome: string) => req<Item>('POST', '/medicamentos', { nome }),
    renomear: (id: number, nome: string) => req<Item>('PUT', `/medicamentos/${id}`, { nome }),
    remover: (id: number) => req<void>('DELETE', `/medicamentos/${id}`),
  },
}

// ------------------------------------------------------------ mapa e previsões

export interface InfoMapa {
  semanas: number[]
  ultima_observada: number
  semana_previsao: number
  previsao: { pronta: boolean; progresso: number; erro: string | null }
  niveis: string[]
}

export interface NiveisSemana<C> {
  semana: number
  tipo: 'observado' | 'previsao'
  regioes: { codigo: C; nivel: string }[]
}

/** Resposta 202: a previsão da próxima semana ainda está sendo calculada. */
export interface EmCalculo {
  calculando: true
  progresso: number
}

function ouEmCalculo<T>(d: T | { progresso: number }): T | EmCalculo {
  return d && typeof d === 'object' && 'regioes' in (d as object)
    ? (d as T)
    : { calculando: true, progresso: (d as { progresso?: number }).progresso ?? 0 }
}

export interface PontoSerie {
  semana: number
  casos: number
  incidencia: number | null
  media: number | null
}
export interface PontoPrevisao {
  semana: number
  horizonte: number
  incidencia: number | null
  inferior: number | null
  superior: number | null
  media: number | null
}
export interface PrevisaoRegiao {
  nome: string
  uf: string
  semana: number
  populacao: number
  limiar_surto: number | null
  serie: PontoSerie[]
  previsao: PontoPrevisao[]
}

export const mapaApi = {
  info: () => req<InfoMapa>('GET', '/mapa/semanas'),
  estados: async (semana: number) =>
    ouEmCalculo(await req<NiveisSemana<string>>('GET', `/mapa/estados?semana=${semana}`)),
  municipios: async (uf: string, semana: number) =>
    ouEmCalculo(await req<NiveisSemana<number>>('GET', `/mapa/municipios/${uf}?semana=${semana}`)),
  previsaoEstado: (uf: string) => req<PrevisaoRegiao>('GET', `/previsoes/estados/${uf}`),
  previsaoMunicipio: (mun6: number) => req<PrevisaoRegiao>('GET', `/previsoes/municipios/${mun6}`),
}

export function somenteDigitos(v: string) {
  return v.replace(/\D/g, '')
}

export function formatarTelefone(numero: string) {
  const d = somenteDigitos(numero).replace(/^55/, '')
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`
  return numero
}

export function mascaraTelefone(v: string) {
  const d = somenteDigitos(v).slice(0, 11)
  if (d.length <= 2) return d
  if (d.length <= 6) return `(${d.slice(0, 2)}) ${d.slice(2)}`
  if (d.length <= 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`
  return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`
}

export function mascaraCnpj(v: string) {
  const d = somenteDigitos(v).slice(0, 14)
  return d
    .replace(/^(\d{2})(\d)/, '$1.$2')
    .replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3')
    .replace(/\.(\d{3})(\d)/, '.$1/$2')
    .replace(/(\d{4})(\d)/, '$1-$2')
}
