/**
 * DADOS SIMULADOS.
 *
 * Enquanto o modelo (LSTM sobre vendas ANVISA + Google Trends + INMET) não está ligado ao
 * backend, este módulo gera séries determinísticas e plausíveis por região, doença e semana
 * para que o mapa, a linha do tempo e os painéis possam ser desenvolvidos. Substitua as
 * funções exportadas por chamadas à API quando o endpoint de risco existir.
 */
import type { Doenca } from '../config'

export const SEMANAS = 52
export const ANO_ATUAL = new Date().getFullYear()
export const ANOS = Array.from({ length: 7 }, (_, i) => ANO_ATUAL - 6 + i)

export function semanaAtual(): number {
  const hoje = new Date()
  const inicio = new Date(hoje.getFullYear(), 0, 1)
  const dias = Math.floor((hoje.getTime() - inicio.getTime()) / 86_400_000)
  return Math.min(SEMANAS, Math.max(1, Math.ceil((dias + inicio.getDay() + 1) / 7)))
}

/** Última semana com dados para o ano (não há "futuro" no ano corrente). */
export function ultimaSemana(ano: number) {
  return ano >= ANO_ATUAL ? semanaAtual() : SEMANAS
}

function hash(texto: string): number {
  let h = 2166136261
  for (let i = 0; i < texto.length; i++) {
    h ^= texto.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return ((h >>> 0) % 10_000) / 10_000
}

const FATOR_DOENCA: Record<Doenca, number> = { dengue: 1, chikungunya: 0.55, zika: 0.3 }

/** Intensidade relativa (≈ casos esperados, escala arbitrária) de uma região numa semana. */
export function intensidade(regiao: string, doenca: Doenca, ano: number, semana: number): number {
  const pico = 9 + hash(`${regiao}:pico`) * 9 + (hash(`${regiao}:${ano}:desloc`) - 0.5) * 4
  const largura = 5 + hash(`${regiao}:larg`) * 4
  const sazonal = Math.exp(-((semana - pico) ** 2) / (2 * largura ** 2))
  const amplitude = 0.35 + hash(`${regiao}:amp`) * 0.65
  const fatorAno = 0.45 + hash(`${regiao}:${doenca}:${ano}`) * 1.15 + (ano === ANO_ATUAL ? 0.25 : 0)
  const ruido = 0.92 + hash(`${regiao}:${doenca}:${ano}:${semana}`) * 0.16
  return FATOR_DOENCA[doenca] * amplitude * fatorAno * (0.06 + sazonal) * ruido
}

export function serie(regiao: string, doenca: Doenca, ano: number): number[] {
  return Array.from({ length: SEMANAS }, (_, i) => intensidade(regiao, doenca, ano, i + 1))
}

/** Média da mesma semana nos `anosComparacao` anos anteriores. */
export function referencia(
  regiao: string,
  doenca: Doenca,
  ano: number,
  semana: number,
  anosComparacao: number,
): number {
  let soma = 0
  for (let k = 1; k <= anosComparacao; k++) soma += intensidade(regiao, doenca, ano - k, semana)
  return soma / anosComparacao
}

export function serieReferencia(regiao: string, doenca: Doenca, ano: number, anos: number) {
  return Array.from({ length: SEMANAS }, (_, i) => referencia(regiao, doenca, ano, i + 1, anos))
}

/** Variação percentual da semana em relação à média histórica. */
export function variacao(
  regiao: string,
  doenca: Doenca,
  ano: number,
  semana: number,
  anosComparacao: number,
): number {
  const atual = intensidade(regiao, doenca, ano, semana)
  const ref = referencia(regiao, doenca, ano, semana, anosComparacao)
  return ((atual - ref) / ref) * 100
}

export interface Nivel {
  rotulo: string
  cor: string // preenchimento no mapa e na legenda
  texto: string // cor legível para texto sobre o fundo escuro
  contraste: string // cor do texto sobre `cor` (selos)
  ordem: number
}

export const NIVEIS: Nivel[] = [
  // Verde pastel = seguro → azul mais escuro = maior risco.
  // Versões esmaecidas (≈30% de cinza) de #BFE3C8, #DCE9F7, #1E6FD9, #0B2A6B e #1B0F47.
  { rotulo: 'Abaixo do esperado', cor: '#A9C7B2', texto: '#A9C7B2', contraste: '#22324F', ordem: 0 },
  { rotulo: 'Estável', cor: '#C3CDD8', texto: '#C3CDD8', contraste: '#22324F', ordem: 1 },
  { rotulo: 'Atenção', cor: '#5279AE', texto: '#8DA8CF', contraste: '#FFFFFF', ordem: 2 },
  { rotulo: 'Alerta', cor: '#33466B', texto: '#8E9EC0', contraste: '#FFFFFF', ordem: 3 },
  { rotulo: 'Surto provável', cor: '#3B3459', texto: '#A69EC9', contraste: '#FFFFFF', ordem: 4 },
]

export function nivel(variacaoPct: number): Nivel {
  if (variacaoPct < -10) return NIVEIS[0]
  if (variacaoPct < 20) return NIVEIS[1]
  if (variacaoPct < 60) return NIVEIS[2]
  if (variacaoPct < 120) return NIVEIS[3]
  return NIVEIS[4]
}

/** Sinais de entrada do modelo (também simulados) para o painel lateral. */
export function sinais(regiao: string, doenca: Doenca, ano: number, semana: number, anos: number) {
  const v = variacao(regiao, doenca, ano, semana, anos)
  const h = hash(`${regiao}:${ano}:${semana}:sinais`)
  const chuvoso = Math.exp(-((semana - 8) ** 2) / (2 * 9 ** 2))
  return {
    buscas: Math.round(Math.min(100, Math.max(3, 25 + v * 0.35 + h * 20))),
    vendas: v * 0.75 + (h - 0.5) * 18,
    temperatura: 22 + chuvoso * 6 + hash(`${regiao}:temp`) * 5 + (h - 0.5) * 2,
    chuva: Math.round(20 + chuvoso * 180 * (0.5 + hash(`${regiao}:chuva`))),
  }
}

export function rotuloSemana(ano: number, semana: number) {
  const data = new Date(ano, 0, 1 + (semana - 1) * 7)
  const mes = data.toLocaleDateString('pt-BR', { month: 'short' }).replace('.', '')
  return `SE ${String(semana).padStart(2, '0')} · ${mes} ${ano}`
}

export function formatarPct(v: number) {
  const s = Math.round(v)
  return `${s > 0 ? '+' : ''}${s}%`
}
