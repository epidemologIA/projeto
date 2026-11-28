/**
 * Níveis de risco do mapa (vêm da API: /api/mapa) e formatação de semanas epidemiológicas.
 *
 * O nível compara a incidência (casos por 100 mil hab.) com o limiar de surto que o modelo
 * calculou para cada município — semanas passadas usam o dado observado, a próxima semana usa
 * a previsão do modelo. Ver backend/app/mapa.py.
 */

export type NomeNivel = 'baixo' | 'estavel' | 'atencao' | 'alerta' | 'surto'

export interface Nivel {
  id: NomeNivel
  rotulo: string
  descricao: string
  cor: string // preenchimento no mapa e na legenda
  texto: string // cor legível para texto sobre o fundo escuro
  contraste: string // cor do texto sobre `cor` (selos)
  ordem: number
}

// Verde pastel = seguro → azul mais escuro = maior risco (versões esmaecidas da paleta).
export const NIVEIS: Nivel[] = [
  { id: 'baixo', rotulo: 'Baixo', descricao: 'Poucos casos para a região.', cor: '#A9C7B2', texto: '#A9C7B2', contraste: '#22324F', ordem: 0 },
  { id: 'estavel', rotulo: 'Estável', descricao: 'Casos dentro do habitual.', cor: '#C3CDD8', texto: '#C3CDD8', contraste: '#22324F', ordem: 1 },
  { id: 'atencao', rotulo: 'Atenção', descricao: 'Casos subindo em direção ao limiar de surto.', cor: '#5279AE', texto: '#8DA8CF', contraste: '#FFFFFF', ordem: 2 },
  { id: 'alerta', rotulo: 'Alerta', descricao: 'Perto do limiar de surto da região.', cor: '#33466B', texto: '#8E9EC0', contraste: '#FFFFFF', ordem: 3 },
  { id: 'surto', rotulo: 'Surto', descricao: 'Acima do limiar de surto da região.', cor: '#3B3459', texto: '#A69EC9', contraste: '#FFFFFF', ordem: 4 },
]

const POR_ID = new Map(NIVEIS.map((n) => [n.id, n]))

/** Regiões sem modelo/dados naquela semana. */
export const SEM_DADOS = { rotulo: 'Sem dados', cor: '#2a2f2c' }

export function nivelInfo(id: string | undefined): Nivel | undefined {
  return id ? POR_ID.get(id as NomeNivel) : undefined
}

// ---------------------------------------------------------------- semanas

/** 202642 → { ano: 2026, semana: 42 } */
export function partesSemana(yyyyww: number) {
  return { ano: Math.floor(yyyyww / 100), semana: yyyyww % 100 }
}

/** Início aproximado da semana epidemiológica (domingo da semana que contém 4 de janeiro). */
function inicioSemana(yyyyww: number) {
  const { ano, semana } = partesSemana(yyyyww)
  const jan4 = new Date(ano, 0, 4)
  const domingo = new Date(ano, 0, 4 - jan4.getDay())
  return new Date(domingo.getFullYear(), domingo.getMonth(), domingo.getDate() + (semana - 1) * 7)
}

/** 202642 → "SE 42/2026 · out" */
export function rotuloSemana(yyyyww: number) {
  const { ano, semana } = partesSemana(yyyyww)
  const mes = inicioSemana(yyyyww).toLocaleDateString('pt-BR', { month: 'short' }).replace('.', '')
  return `SE ${String(semana).padStart(2, '0')}/${ano} · ${mes}`
}

/** 202642 → "SE 42" */
export function semanaCurta(yyyyww: number) {
  return `SE ${String(partesSemana(yyyyww).semana).padStart(2, '0')}`
}
