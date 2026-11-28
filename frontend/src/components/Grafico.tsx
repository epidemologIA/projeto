import type { PrevisaoRegiao } from '../lib/api'
import { semanaCurta } from '../lib/risco'
import { alfa, COR } from '../tema'

/**
 * Incidência (casos por 100 mil hab.) observada nas últimas semanas + previsão do modelo,
 * com a faixa de incerteza e o limiar de surto da região.
 */
export function GraficoSerie({ dados }: { dados: PrevisaoRegiao }) {
  const L = 300
  const A = 160
  const m = { t: 12, r: 8, b: 22, l: 26 }

  const obs = dados.serie.filter((p) => p.incidencia != null)
  const prev = dados.previsao.filter((p) => p.incidencia != null)
  const pontos = [...obs.map((p) => p.semana), ...prev.map((p) => p.semana)]
  const n = pontos.length
  // sem ponto observado não há onde ancorar a previsão (obs[iHoje] abaixo)
  if (obs.length === 0 || n < 2) return <p className="text-[13px] text-muted">Sem dados suficientes para o gráfico.</p>

  const limiar = dados.limiar_surto ?? null
  const vmax =
    Math.max(
      ...obs.map((p) => p.incidencia!),
      ...prev.map((p) => p.superior ?? p.incidencia!),
      limiar ?? 0,
      1,
    ) * 1.08
  const x = (i: number) => m.l + (i / (n - 1)) * (L - m.l - m.r)
  const y = (v: number) => A - m.b - (v / vmax) * (A - m.t - m.b)
  const linha = (ps: [number, number][]) =>
    ps.map(([i, v], k) => `${k ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')

  const iHoje = obs.length - 1
  const ptsObs = obs.map((p, i) => [i, p.incidencia!] as [number, number])
  const ptsPrev = [[iHoje, obs[iHoje].incidencia!], ...prev.map((p, k) => [iHoje + 1 + k, p.incidencia!])] as [number, number][]
  const sup = [[iHoje, obs[iHoje].incidencia!], ...prev.map((p, k) => [iHoje + 1 + k, p.superior ?? p.incidencia!])] as [number, number][]
  const inf = [[iHoje, obs[iHoje].incidencia!], ...prev.map((p, k) => [iHoje + 1 + k, p.inferior ?? p.incidencia!])] as [number, number][]
  const faixa = `${linha(sup)}${linha([...inf].reverse()).replace('M', 'L')}Z`
  const marcas = [...new Set([0, Math.round((n - 1) / 3), Math.round((2 * (n - 1)) / 3), n - 1])]

  return (
    <figure>
      <svg viewBox={`0 0 ${L} ${A}`} className="w-full" role="img" aria-label="Incidência observada e prevista">
        {[0.5, 1].map((f) => (
          <g key={f}>
            <line x1={m.l} x2={L - m.r} y1={y(vmax * f / 1.08)} y2={y(vmax * f / 1.08)} stroke={alfa(COR.branco, 0.06)} />
            <text x={m.l - 4} y={y(vmax * f / 1.08) + 3} fill={COR.textoFraco} fontSize="8" textAnchor="end">
              {Math.round((vmax * f) / 1.08)}
            </text>
          </g>
        ))}
        {limiar != null && limiar < vmax && (
          <g>
            <line x1={m.l} x2={L - m.r} y1={y(limiar)} y2={y(limiar)} stroke={alfa(COR.texto, 0.45)} strokeDasharray="2 3" />
            <text x={L - m.r} y={y(limiar) - 3} fill={COR.textoSuave} fontSize="8" textAnchor="end">limiar de surto</text>
          </g>
        )}
        <path d={faixa} fill={alfa(COR.destaque, 0.16)} />
        <path d={linha(ptsObs)} fill="none" stroke={COR.destaque} strokeWidth="2" strokeLinejoin="round" />
        <path d={linha(ptsPrev)} fill="none" stroke={COR.destaque} strokeWidth="2" strokeDasharray="4 3" strokeLinejoin="round" />
        <line x1={x(iHoje)} x2={x(iHoje)} y1={m.t} y2={A - m.b} stroke={alfa(COR.texto, 0.35)} />
        <circle cx={x(iHoje)} cy={y(obs[iHoje].incidencia!)} r="3.2" fill={COR.destaque} stroke={COR.fundo} strokeWidth="1.5" />
        {marcas.map((i) => (
          <text key={i} x={x(i)} y={A - 6} fill={COR.textoFraco} fontSize="8.5" textAnchor="middle">
            {semanaCurta(pontos[i])}
          </text>
        ))}
      </svg>
      <figcaption className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-muted">
        <span className="flex items-center gap-1.5"><i className="inline-block h-0.5 w-4 bg-accent" /> Observado</span>
        <span className="flex items-center gap-1.5"><i className="inline-block w-4 border-t-2 border-dashed border-accent" /> Previsto</span>
        <span className="flex items-center gap-1.5"><i className="inline-block h-2.5 w-4 rounded-sm bg-accent/20" /> Faixa provável</span>
      </figcaption>
      <p className="mt-2 text-[11px] text-faint">Casos por 100 mil habitantes, por semana epidemiológica.</p>
    </figure>
  )
}
