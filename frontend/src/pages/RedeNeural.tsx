import { useEffect, useRef, useState } from 'react'
import { CAMADAS, CIDADES, ENTRADAS, GRUPO_COR, LIMIARES, criarRede, pct } from '../lib/redeNeural'
import type { CamadaId, Fase, Grupo } from '../lib/redeNeural'

const NIVEIS: [number, string, string][] = [
  [LIMIARES.surto, 'surto', '#e5484d'],
  [LIMIARES.alerta, 'alerta', '#e8743a'],
  [LIMIARES.atencao, 'atenção', '#e0a33a'],
  [0, 'estável', '#4f9d69'],
]
// faixas da barra de risco geradas dos próprios limiares
const GRADIENTE = (() => {
  const [s, a, t] = [LIMIARES.surto, LIMIARES.alerta, LIMIARES.atencao].map(v => `${v * 100}%`)
  return `linear-gradient(90deg, #4f9d69 0 ${t}, #e0a33a ${t} ${a}, #e8743a ${a} ${s}, #e5484d ${s} 100%)`
})()
const GRUPOS: [Grupo, string][] = [
  ['casos', 'Casos e perfil dos casos (SINAN), cidade e vizinhos'],
  ['clima', 'Clima da semana (NASA POWER)'],
  ['contexto', 'Época do ano, população e região'],
]

export default function RedeNeural() {
  const cvRef = useRef<HTMLCanvasElement>(null)
  const rede = useRef<ReturnType<typeof criarRede> | null>(null)
  const [cidade, setCidade] = useState('250750')
  const [semana, setSemana] = useState(7)
  const [fase, setFase] = useState<Fase>('pronto')
  const [sel, setSel] = useState<CamadaId>('g1')
  const [pausado, setPausado] = useState(false)

  useEffect(() => {
    const r = criarRede(cvRef.current!, {
      aoMudar: (s, f) => { setSemana(s); setFase(f) },
      aoSelecionar: setSel,
    })
    rede.current = r
    const reduz = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const t = reduz ? 0 : window.setTimeout(r.iniciar, 900)
    return () => { clearTimeout(t); r.destruir() }
  }, [])

  const c = CIDADES[cidade]
  const max = Math.max(...c.serie.map(s => s[1]), 1)
  const pronto = fase === 'pronto'
  const [, nivel, corNivel] = NIVEIS.find(([l]) => c.prob >= l)!
  const camada = CAMADAS.find(x => x.id === sel)!

  const selecionar = (id: CamadaId) => rede.current?.selecionar(id)
  const rodar = () => { setPausado(false); rede.current?.iniciar() }
  const pausar = () => { rede.current?.pausar(!pausado); setPausado(!pausado) }
  const trocar = (v: string) => { setCidade(v); setPausado(false); rede.current?.setCidade(v) }

  return (
    <main className="min-h-full px-5 pb-20 pt-28">
      <div className="mx-auto grid max-w-[1180px] gap-6">
        <header className="grid max-w-[70ch] gap-3">
          <div className="rotulo text-accent-2">Como funciona · rede neural GRU</div>
          <h1 className="text-[30px] font-light leading-[1.12] sm:text-[40px]">
            Como a rede neural lê 8 semanas e estima o risco de surto
          </h1>
          <p className="text-muted">
            Cada semana, a rede recebe 33 sinais do município: casos, clima e contexto. Ela lê as últimas 8
            semanas uma por vez, guarda uma memória do que viu e, no fim, dá a probabilidade de surto daqui
            a 2 semanas.
          </p>
        </header>

        <div className="flex flex-wrap items-center gap-2.5">
          <label htmlFor="cidade" className="text-[13px] text-muted">Município</label>
          <select id="cidade" className="campo w-auto" value={cidade} onChange={e => trocar(e.target.value)}>
            {Object.entries(CIDADES)
              .sort(([, a], [, b]) => a.nome.localeCompare(b.nome, 'pt-BR'))
              .map(([id, x]) => <option key={id} value={id}>{x.nome}</option>)}
          </select>
          <button type="button" className="btn-accent" onClick={rodar}>▶ Executar previsão</button>
          <button type="button" className="btn-line" onClick={pausar}>{pausado ? 'Continuar' : 'Pausar'}</button>
          <span className="text-[12.5px] text-faint">
            Passe o mouse numa entrada ou neurônio para ver as ligações. Clique numa camada para ver o que ela faz.
          </span>
        </div>

        <div className="overflow-x-auto rounded-[14px] border border-white/10 bg-bg" aria-label="Diagrama animado da rede neural">
          <div className="relative min-w-[900px]">
            <canvas
              ref={cvRef}
              role="img"
              aria-label="Rede neural: 33 entradas, duas camadas GRU de 64 neurônios e uma saída com a probabilidade de surto"
              className="block h-[640px] w-full"
            />
          </div>
        </div>

        <div className="grid grid-cols-4 gap-1.5 sm:grid-cols-8" aria-label="As 8 semanas lidas pela rede">
          {c.serie.map(([se, n], k) => {
            const on = k === semana && fase === 'semanas'
            return (
              <div key={se} className={`grid min-w-0 gap-1 rounded-[8px] border px-2 pb-1.5 pt-2 transition-colors ${on ? 'border-accent-2 bg-accent-2/8' : 'border-white/10 bg-bg-2'}`}>
                <span className="font-mono text-[11px] tracking-wide text-muted">SE {se}</span>
                <span className="text-[16px] font-semibold tabular-nums">{n}</span>
                <span className="h-1 overflow-hidden rounded-sm bg-line"><i className="block h-full bg-accent-2" style={{ width: `${(n / max) * 100}%` }} /></span>
              </div>
            )
          })}
        </div>

        <div className="grid items-start gap-4 md:grid-cols-[1.3fr_1fr]">
          <section className="painel grid min-w-0 gap-2.5 p-5" aria-live="polite">
            <div className="flex flex-wrap gap-1.5" role="group" aria-label="Camadas">
              {CAMADAS.map(x => (
                <button
                  key={x.id}
                  type="button"
                  aria-pressed={sel === x.id}
                  onClick={() => selecionar(x.id)}
                  className={`rounded-full border px-3 py-1 text-[12.5px] font-medium ${sel === x.id ? 'border-accent-2 bg-accent-2/8 text-ink' : 'border-white/10 text-muted'}`}
                >
                  {x.nome}
                </button>
              ))}
            </div>
            <h2 className="text-[17px] font-semibold">{camada.nome}</h2>
            <div className="font-mono text-[12px] text-accent-2">
              Neurônios: {camada.n} · <b className="font-medium text-alert">Ativação: {camada.ativ}</b>
            </div>
            <p className="max-w-[65ch] text-muted">{camada.texto}</p>
            {sel === 'in' ? (
              <ul className="grid gap-1.5">
                {GRUPOS.map(([g, t]) => (
                  <li key={g} className="flex items-baseline gap-2 text-[13.5px] text-muted">
                    <span className="size-2 flex-none translate-y-px rounded-full" style={{ background: GRUPO_COR[g] }} />
                    {ENTRADAS.filter(e => e[1] === g).length} sinais · {t}
                  </li>
                ))}
              </ul>
            ) : (
              <CurvaAtivacao tipo={sel === 'out' ? 'sig' : 'tanh'} />
            )}
          </section>

          <section className="painel grid min-w-0 gap-3 p-5" aria-live="polite">
            <h2 className="text-[17px] font-semibold">Resultado para {c.nome}</h2>
            <div className="flex flex-wrap items-baseline gap-2.5">
              <span className="text-[40px] font-semibold leading-none tabular-nums">{pronto ? pct(c.prob) : '–'}</span>
              <span
                className="rounded-full px-2.5 py-0.5 text-[12px] font-semibold"
                style={pronto ? { background: `${corNivel}2e`, color: corNivel } : { color: '#9a9d96' }}
              >
                {pronto ? nivel : 'aguardando'}
              </span>
            </div>
            <div
              aria-hidden
              className="relative h-2.5 rounded-[5px] opacity-85"
              style={{ background: GRADIENTE }}
            >
              <i className="absolute -top-1 h-[18px] w-[3px] -translate-x-1/2 rounded-sm bg-ink transition-[left] duration-500 motion-reduce:transition-none" style={{ left: `${pronto ? c.prob * 100 : 0}%` }} />
            </div>
            {/* marcas na posição real de cada limiar */}
            <div className="relative h-4 font-mono text-[11px] text-faint">
              {[0, LIMIARES.atencao, LIMIARES.alerta, LIMIARES.surto, 1].map((v, i, a) => (
                <span
                  key={v}
                  className={`absolute ${i === 0 ? '' : i === a.length - 1 ? '-translate-x-full' : '-translate-x-1/2'}`}
                  style={{ left: `${v * 100}%` }}
                >
                  {Math.round(v * 100)}%
                </span>
              ))}
            </div>
            <div className="flex flex-wrap gap-x-3 gap-y-1 text-[12px] text-muted">
              {[...NIVEIS].reverse().map(([, nome, cor]) => (
                <span key={nome} className="flex items-center gap-1.5">
                  <i className="size-2 rounded-full" style={{ background: cor }} />
                  {nome}
                </span>
              ))}
            </div>
            <p className="text-muted">
              {pronto
                ? `${nivel === 'estável' ? 'Probabilidade baixa' : `Nível ${nivel}`}: o limiar de surto deste município é ${c.limiar.toLocaleString('pt-BR')} casos por 100 mil por semana.`
                : 'A rede está lendo as 8 semanas.'}
            </p>
            <table className="w-full border-collapse text-[13.5px] tabular-nums">
              <thead>
                <tr className="border-b border-line text-left text-[12px] text-faint">
                  <th className="px-1 py-1.5 font-medium">Semana à frente</th>
                  <th className="px-1 py-1.5 font-medium">Casos por 100 mil</th>
                </tr>
              </thead>
              <tbody>
                {c.prev.map((v, i) => (
                  <tr key={i} className="border-b border-line">
                    <td className="px-1 py-1.5">+{i + 1} semana{i ? 's' : ''}</td>
                    <td className="px-1 py-1.5">{v.toLocaleString('pt-BR')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="text-[12.5px] text-faint">
              Casos e previsões são reais (SINAN e o modelo do sistema, semana 42 de 2026). O resultado em
              produção vem do XGBoost, que teve o mesmo desempenho da GRU nos testes. Os valores dentro da
              rede na animação são ilustrativos.
            </p>
          </section>
        </div>
      </div>
    </main>
  )
}

function CurvaAtivacao({ tipo }: { tipo: 'sig' | 'tanh' }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = ref.current!, w = c.clientWidth || 300, h = 110, d = Math.min(2, window.devicePixelRatio || 1)
    c.width = w * d; c.height = h * d
    const g = c.getContext('2d')!; g.setTransform(d, 0, 0, d, 0, 0)
    g.strokeStyle = '#292e29'; g.lineWidth = 1
    g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.moveTo(w / 2, 4); g.lineTo(w / 2, h - 4); g.stroke()
    g.strokeStyle = '#e5484d'; g.lineWidth = 2; g.beginPath()
    for (let i = 0; i <= w; i++) {
      const x = (i / w - 0.5) * 10, y = tipo === 'sig' ? (1 / (1 + Math.exp(-x))) * 2 - 1 : Math.tanh(x)
      const py = h / 2 - y * (h / 2 - 10)
      if (i) g.lineTo(i, py); else g.moveTo(i, py)
    }
    g.stroke(); g.fillStyle = '#9a9d96'; g.font = '11px ui-monospace, monospace'
    g.fillText(tipo === 'sig' ? 'sigmoide: saída entre 0 e 1' : 'tanh: saída entre −1 e 1', 8, 14)
  }, [tipo])
  return <canvas ref={ref} aria-hidden className="block h-[110px] w-full max-w-[320px]" />
}
