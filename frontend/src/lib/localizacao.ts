/** Estado (UF) aproximado do visitante a partir do IP público, para abrir o mapa nele. */
import { UFS } from '../config'

const SERVICO = 'https://ipwho.is/?fields=success,country_code,region_code'
const LIMITE_MS = 2500
const CHAVE_SESSAO = 'epidemia:mapa-geo'

const SIGLAS = new Set<string>(UFS.map(([sigla]) => sigla))

/**
 * Devolve a sigla da UF do visitante, ou null quando não dá para saber
 * (erro, demora, fora do Brasil). Consulta no máximo uma vez por sessão do navegador.
 */
export async function ufDoVisitante(): Promise<string | null> {
  if (sessionStorage.getItem(CHAVE_SESSAO)) return null
  sessionStorage.setItem(CHAVE_SESSAO, '1')

  const controle = new AbortController()
  const timer = setTimeout(() => controle.abort(), LIMITE_MS)
  try {
    const r = await fetch(SERVICO, { signal: controle.signal })
    if (!r.ok) return null
    const d: { success?: boolean; country_code?: string; region_code?: string } = await r.json()
    if (!d.success || d.country_code !== 'BR') return null
    const uf = d.region_code?.toUpperCase() ?? ''
    return SIGLAS.has(uf) ? uf : null
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}
