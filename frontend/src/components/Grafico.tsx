import { SEMANAS } from '../lib/risco'
import { alfa, COR } from '../tema'

/** Série semanal do ano analisado vs. média histórica, com marcador da semana atual. */
export function GraficoSerie({
  atual,
  referencia,
  semana,
  ultima,
  anosComparacao,
}: {
  atual: number[]
  referencia: number[]
  semana: number
  ultima: number
  anosComparacao: number
}) {
  const L = 300
  const A = 150
  const m = { t: 10, r: 6, b: 22, l: 6 }
  const max = Math.max(...atual.slice(0, ultima), ...referencia) * 1.1
  const x = (i: number) => m.l + (i / (SEMANAS - 1)) * (L - m.l - m.r)
  const y = (v: number) => A - m.b - (v / max) * (A - m.t - m.b)
  const caminho = (s: number[]) => s.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')
  const visivel = atual.slice(0, ultima)
  const area = `${caminho(visivel)}L${x(visivel.length - 1)},${y(0)}L${x(0)},${y(0)}Z`

  return (
    <figure>
      <svg viewBox={`0 0 ${L} ${A}`} className="w-full" role="img" aria-label="Série semanal">
        {[0.25, 0.5, 0.75].map((f) => (
          <line key={f} x1={m.l} x2={L - m.r} y1={y(max * f)} y2={y(max * f)} stroke={alfa(COR.azulClaro, 0.08)} />
        ))}
        <path d={area} fill={alfa(COR.azul, 0.22)} />
        <path d={caminho(referencia)} fill="none" stroke={COR.textoSuave} strokeWidth="1.3" strokeDasharray="3 3" />
        <path d={caminho(visivel)} fill="none" stroke={COR.azul} strokeWidth="2" strokeLinejoin="round" />
        <line x1={x(semana - 1)} x2={x(semana - 1)} y1={m.t} y2={A - m.b} stroke={COR.azulClaro} strokeOpacity=".5" />
        <circle cx={x(semana - 1)} cy={y(atual[semana - 1])} r="3.5" fill={COR.verdePastel} stroke={COR.fundo} strokeWidth="1.5" />
        {[1, 13, 26, 39, 52].map((s) => (
          <text key={s} x={x(s - 1)} y={A - 6} fill={COR.textoFraco} fontSize="9" textAnchor="middle">
            SE {s}
          </text>
        ))}
      </svg>
      <figcaption className="mt-2 flex gap-4 text-[11px] text-muted">
        <span className="flex items-center gap-1.5">
          <i className="inline-block h-0.5 w-4 bg-accent" /> Ano analisado
        </span>
        <span className="flex items-center gap-1.5">
          <i className="inline-block w-4 border-t border-dashed border-muted" /> Média de {anosComparacao}{' '}
          {anosComparacao === 1 ? 'ano' : 'anos'}
        </span>
      </figcaption>
    </figure>
  )
}
