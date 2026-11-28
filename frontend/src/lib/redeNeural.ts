/**
 * Animação em canvas da rede GRU da página "Rede neural".
 * Casos, previsões e limiares são reais (inference.py, semana 202642); os valores dentro da rede
 * (ativações e pesos) são ilustrativos.
 */
import { COR } from '../tema'

export type Cidade = {
  nome: string
  limiar: number
  prob: number
  prev: number[]
  serie: [number, number][]
}

export const CIDADES: Record<string, Cidade> = {
  '250750': {
    nome: 'João Pessoa/PB', limiar: 45.0, prob: 0.018, prev: [10.6, 9.4, 9.0, 8.2],
    serie: [[35, 77], [36, 83], [37, 80], [38, 74], [39, 79], [40, 95], [41, 103], [42, 100]],
  },
  '521190': {
    nome: 'Jataí/GO', limiar: 248.9, prob: 0.025, prev: [15.0, 16.8, 19.1, 18.5],
    serie: [[35, 18], [36, 12], [37, 10], [38, 9], [39, 16], [40, 17], [41, 29], [42, 15]],
  },
}

/** Limiares de probabilidade dos níveis de alerta (models/manifest.json). */
export const LIMIARES = { atencao: 0.189, alerta: 0.303, surto: 0.561 }

export const GRUPO_COR = { casos: '#7ce8c4', clima: COR.destaqueHover, contexto: COR.textoSuave } as const
export type Grupo = keyof typeof GRUPO_COR

// 33 entradas do modelo (models/manifest.json), na mesma ordem
export const ENTRADAS: [string, Grupo][] = [
  ['casos de dengue', 'casos'], ['casos de chikungunya', 'casos'], ['casos de zika', 'casos'],
  ['casos (total)', 'casos'], ['incidência /100 mil', 'casos'], ['tendência 4 sem.', 'casos'],
  ['incidência vizinhos 50 km', 'casos'], ['% hospitalizados', 'casos'], ['% casos graves', 'casos'],
  ['% dor articular', 'casos'], ['% manchas na pele', 'casos'], ['% febre', 'casos'],
  ['% crianças', 'casos'], ['% importados', 'casos'], ['% testados', 'casos'],
  ['chuva (mm)', 'clima'], ['temp. média', 'clima'], ['temp. máxima', 'clima'],
  ['temp. mínima', 'clima'], ['umidade', 'clima'], ['ponto de orvalho', 'clima'],
  ['vento', 'clima'], ['radiação solar', 'clima'], ['dias com chuva', 'clima'],
  ['chuva máx. no dia', 'clima'], ['semana do ano (sen)', 'contexto'],
  ['semana do ano (cos)', 'contexto'], ['população (log)', 'contexto'], ['região Norte', 'contexto'],
  ['região Nordeste', 'contexto'], ['região Sudeste', 'contexto'], ['região Sul', 'contexto'],
  ['região Centro-Oeste', 'contexto'],
]

export type CamadaId = 'in' | 'g1' | 'g2' | 'out'
export const CAMADAS: { id: CamadaId; titulo: string; n: number; mostra: number; ativ: string; nome: string; texto: string }[] = [
  { id: 'in', titulo: 'ENTRADAS', n: 33, mostra: 33, ativ: 'nenhuma', nome: 'Entradas',
    texto: 'Os 33 sinais de uma semana do município. Casos usam só o que já tinha sido notificado naquela semana, como acontece na vida real. A rede recebe 8 semanas seguidas, uma de cada vez.' },
  { id: 'g1', titulo: 'GRU 1', n: 64, mostra: 24, ativ: 'tanh + portões sigmoide', nome: 'Camada GRU 1',
    texto: 'Uma GRU é uma camada com memória. A cada semana, os portões decidem quanto da memória antiga manter e quanto trocar pela semana nova. Assim a rede percebe subidas e quedas, não só o valor de uma semana.' },
  { id: 'g2', titulo: 'GRU 2', n: 64, mostra: 24, ativ: 'tanh + portões sigmoide', nome: 'Camada GRU 2',
    texto: 'A segunda GRU lê a memória da primeira e combina padrões mais longos, como chuva alta algumas semanas antes de casos subirem. Depois da 8ª semana, o estado final dela resume as 8 semanas.' },
  { id: 'out', titulo: 'SAÍDA', n: 1, mostra: 1, ativ: 'sigmoide', nome: 'Saída',
    texto: 'Um único neurônio transforma o resumo em um número entre 0 e 1: a probabilidade de surto daqui a 2 semanas. O sistema compara esse número com os limiares de atenção, alerta e surto.' },
]

export type Fase = 'semanas' | 'saida' | 'pronto'
export type Eventos = {
  /** semana sendo lida (0–7) e fase da animação */
  aoMudar: (semana: number, fase: Fase) => void
  aoSelecionar: (id: CamadaId) => void
}

type Pt = [number, number]
type Curva = Pt[] & { f: number }
type Painel = (typeof CAMADAS)[number] & { x: number; ys: number[]; rect: [number, number, number, number]; head: number }

const H = 640
const MONO = "ui-monospace, SFMono-Regular, Menlo, monospace"

/** pseudo-aleatório com semente (desenho estável entre quadros) */
function rng(seed: number) {
  let s = seed >>> 0
  return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296
}
const hexA = (h: string, a: number) => {
  const n = parseInt(h.slice(1), 16)
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`
}
export const pct = (p: number) => (p * 100).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + '%'

// pesos ilustrativos (cor: verde positivo, vermelho negativo, creme perto de 0)
const PESO = (() => { const r = rng(11); return Array.from({ length: 24 }, () => Array.from({ length: 33 }, () => (r() - 0.5) * 0.9)) })()
const W2 = (() => { const r = rng(21); return Array.from({ length: 24 }, () => Array.from({ length: 24 }, () => r() * 2 - 1)) })()
const W3 = (() => { const r = rng(31); return Array.from({ length: 24 }, () => r() * 2 - 1) })()
const S1 = PESO.map(l => Math.tanh(l.reduce((a, b) => a + b, 0)))
const corPeso = (w: number) => (w > 0.3 ? '90,220,140' : w < -0.3 ? '235,80,80' : '245,225,185')

/** Liga a animação ao canvas. Devolve os controles; chame `destruir` ao desmontar. */
export function criarRede(cv: HTMLCanvasElement, ev: Eventos) {
  const ctx = cv.getContext('2d')!
  const reduz = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  let W = 900, dpr = 1
  let geo!: { panels: Painel[]; hub: Pt; P: { inHub: Curva[]; hubG1: Curva[]; g1g2: { a: number; b: number; c: Curva }[]; g2out: Curva[] } }
  let fundo!: HTMLCanvasElement, lc!: HTMLCanvasElement, lctx!: CanvasRenderingContext2D
  let gc!: HTMLCanvasElement, gctx!: CanvasRenderingContext2D
  const RF = rng(5) // fase própria de cada curva: brilho, cor e balanço dessincronizados

  const ativ = { in: new Array(33).fill(0), g1: new Array(24).fill(0), g2: new Array(24).fill(0), out: [0] }
  let particulas: { c: Curva; t: number; v: number; cor: string }[] = []
  let semana = -1, fase: Fase = 'pronto', t0 = 0, sel: CamadaId = 'g1', pausado = false, cidade = '250750'
  let hov: { l: CamadaId; i: number } | null = null
  let relogio = 0, ultimo = performance.now(), raf = 0
  const timers: number[] = []

  function curva(a: Pt, b: Pt): Curva {
    const dx = (b[0] - a[0]) * 0.55
    return Object.assign([a, [a[0] + dx, a[1]] as Pt, [b[0] - dx, b[1]] as Pt, b], { f: RF() * 6.283 })
  }
  function lente(a: Pt, b: Pt, cy: number): Curva {
    const dx = (b[0] - a[0]) * 0.5
    return Object.assign([a, [a[0] + dx, a[1] + (a[1] - cy) * 0.35] as Pt, [b[0] - dx, b[1] + (b[1] - cy) * 0.35] as Pt, b], { f: RF() * 6.283 })
  }
  // curva com os pontos de controle balançando no tempo (as pontas ficam presas nos neurônios)
  function mov(c: Curva, tm: number): Pt[] {
    const s1 = Math.sin(tm * 0.9 + c.f) * 9, s2 = Math.cos(tm * 0.7 + c.f * 1.3) * 9
    return [c[0], [c[1][0], c[1][1] + s1], [c[2][0], c[2][1] + s2], c[3]]
  }
  function at(c: Curva, t: number): Pt {
    const u = 1 - t, [p0, p1, p2, p3] = mov(c, relogio)
    return [u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
      u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1]]
  }

  function layout() {
    const box = cv.parentElement!.getBoundingClientRect()
    W = Math.max(900, box.width); dpr = Math.min(2, window.devicePixelRatio || 1)
    cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + 'px'
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    const top = 96, bot = H - 28, cy = (top + bot) / 2
    const xs = { in: 200, g1: W * 0.47, g2: W * 0.68, out: W * 0.89 }
    const panels: Painel[] = CAMADAS.map(c => {
      const x = xs[c.id], wide = c.id === 'in'
      const pw = wide ? 196 : 76, px = wide ? x - pw + 14 : x - pw / 2
      const ys: number[] = []
      if (c.mostra === 1) ys.push(cy)
      else for (let i = 0; i < c.mostra; i++) ys.push(top + 14 + (i * (bot - top - 28)) / (c.mostra - 1))
      const py = c.mostra === 1 ? cy - 56 : top - 4, ph = c.mostra === 1 ? 112 : bot - top + 8
      return { ...c, x, ys, rect: [px, py - 58, pw, ph + 58], head: py - 50 }
    })
    const hub: Pt = [(xs.in + xs.g1) / 2 - 20, cy]
    const [pin, pg1, pg2, pout] = panels
    const P = {
      inHub: pin.ys.map(y => curva([pin.x, y], hub)),
      hubG1: pg1.ys.map(y => curva(hub, [pg1.x, y])),
      // malha completa GRU1→GRU2 (24×24) em forma de lente
      g1g2: pg1.ys.flatMap((ya, a) => pg2.ys.map((yb, b) => ({ a, b, c: lente([pg1.x, ya], [pg2.x, yb], cy) }))),
      g2out: pg2.ys.map(y => lente([pg2.x, y], [pout.x, pout.ys[0]], cy)),
    }
    geo = { panels, hub, P }
    fundo = estrelas()
    // camada só das linhas (lc) e cópia em meia resolução desfocada (gc) para o brilho
    lc = document.createElement('canvas'); lc.width = W * dpr; lc.height = H * dpr
    lctx = lc.getContext('2d')!; lctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    gc = document.createElement('canvas'); gc.width = W / 2; gc.height = H / 2; gctx = gc.getContext('2d')!
  }

  function estrelas() {
    const o = document.createElement('canvas'); o.width = W * dpr; o.height = H * dpr
    const g = o.getContext('2d')!; g.scale(dpr, dpr)
    g.fillStyle = COR.fundo; g.fillRect(0, 0, W, H)
    const neb: [number, number, number, string][] = [
      [W * 0.3, H * 0.35, 380, 'rgba(30,118,225,0.16)'], [W * 0.7, H * 0.6, 420, 'rgba(124,232,196,0.07)'],
      [W * 0.55, H * 0.15, 300, 'rgba(120,80,200,0.10)'], [W * 0.15, H * 0.85, 260, 'rgba(30,118,225,0.08)'],
    ]
    neb.forEach(([x, y, r, c]) => {
      const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, c); gr.addColorStop(1, 'rgba(0,0,0,0)')
      g.fillStyle = gr; g.fillRect(0, 0, W, H)
    })
    const r = rng(3)
    for (let i = 0; i < 260; i++) {
      g.fillStyle = `rgba(239,237,230,${0.15 + r() * 0.5})`; const s = r() < 0.9 ? 1 : 1.8
      g.fillRect(r() * W, r() * H, s, s)
    }
    return o
  }

  function entradasDaSemana(k: number) {
    // casos reais normalizados; demais sinais: padrão estável e ilustrativo por semana
    const c = CIDADES[cidade], max = Math.max(...c.serie.map(s => s[1]), 1)
    const r = rng(100 + k * 31 + (Number(cidade) % 97))
    return ENTRADAS.map((_, i) =>
      i === 3 || i === 0 ? c.serie[k][1] / max
        : i === 4 ? (c.serie[k][1] / max) * 0.9
          : i === 5 ? 0.5 + (c.serie[k][1] - c.serie[Math.max(0, k - 3)][1]) / max
            : 0.15 + r() * 0.7)
  }
  function passoGRU(x: number[]) {
    for (let j = 0; j < 24; j++) {
      let s = 0; for (let i = 0; i < 33; i++) s += PESO[j][i] * x[i]
      ativ.g1[j] = 0.55 * ativ.g1[j] + 0.45 * Math.abs(Math.tanh(s * 1.6))
    }
    for (let j = 0; j < 24; j++) ativ.g2[j] = 0.65 * ativ.g2[j] + 0.35 * ativ.g1[(j * 7) % 24]
  }

  function disparar(grupo: keyof typeof geo.P, n: number, dur: number, cor = '124,232,196') {
    const paths = geo.P[grupo] as (Curva | { c: Curva })[]
    for (let i = 0; i < n; i++) {
      const p = paths[Math.floor(Math.random() * paths.length)]
      particulas.push({ c: 'c' in p ? p.c : p, t: 0, v: 1 / (dur * (0.7 + Math.random() * 0.6)), cor })
    }
  }
  // fluxo contínuo de pulsos pelas ligações, mesmo parado
  function ambiente(dt: number) {
    if (reduz) return
    const grupos = ['inHub', 'hubG1', 'g1g2', 'g1g2', 'g2out'] as const
    const cores = ['245,235,215', '90,220,140', '235,90,90']
    for (let n = dt * (fase === 'semanas' ? 25 : 70); n > 0; n--)
      if (Math.random() < n) disparar(grupos[Math.floor(Math.random() * 5)], 1, 1.8, cores[Math.floor(Math.random() * 3)])
  }

  const avisa = () => ev.aoMudar(semana, fase)
  function iniciar() {
    Object.values(ativ).forEach(a => a.fill(0))
    particulas = []; semana = 0; fase = 'semanas'; t0 = performance.now(); pausado = false
    if (reduz) {
      for (let k = 0; k < 8; k++) passoGRU(entradasDaSemana(k))
      ativ.in = entradasDaSemana(7); semana = 7; concluir()
    } else avisa()
  }
  function concluir() { fase = 'pronto'; ativ.out[0] = 1; avisa() }

  const DUR_SEM = 1.1, DUR_SAIDA = 1.4
  function loop(agora: number) {
    const dt = Math.min(0.05, (agora - ultimo) / 1000); ultimo = agora
    if (!pausado && !reduz) relogio += dt
    if (!pausado) {
      if (fase === 'semanas') {
        const e = (agora - t0) / 1000, k = Math.min(7, Math.floor(e / DUR_SEM))
        if (k !== semana || e < 0.02) {
          semana = k; ativ.in = entradasDaSemana(k); passoGRU(ativ.in); avisa()
          disparar('inHub', 26, 0.55)
          timers.push(window.setTimeout(() => disparar('hubG1', 22, 0.5), 380))
          timers.push(window.setTimeout(() => disparar('g1g2', 18, 0.6, '36,144,252'), 650))
        }
        if (e >= 8 * DUR_SEM) { fase = 'saida'; t0 = agora; avisa() }
      } else if (fase === 'saida') {
        const e = (agora - t0) / 1000
        if (e < 0.05) disparar('g2out', 30, 0.8, '229,72,77')
        ativ.out[0] = Math.min(1, e / DUR_SAIDA)
        if (e >= DUR_SAIDA) concluir()
      }
      ambiente(dt)
      particulas.forEach(p => (p.t += p.v * dt))
      particulas = particulas.filter(p => p.t < 1)
    }
    desenhar(relogio)
    raf = requestAnimationFrame(loop)
  }

  function traco(g: CanvasRenderingContext2D, c: Curva, rgb: string, a: number, lw: number, tm: number) {
    const [p0, p1, p2, p3] = mov(c, tm)
    g.strokeStyle = `rgba(${rgb},${Math.min(1, a)})`; g.lineWidth = lw
    g.beginPath(); g.moveTo(p0[0], p0[1]); g.bezierCurveTo(p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]); g.stroke()
  }
  // ligações do neurônio sob o mouse: o que chega nele e o que sai dele
  function destaques(): Curva[] {
    const { P } = geo, { l, i } = hov!
    if (l === 'in') return [P.inHub[i], ...P.hubG1]
    if (l === 'g1') return [...P.inHub, P.hubG1[i], ...P.g1g2.filter(e => e.a === i).map(e => e.c)]
    if (l === 'g2') return [...P.g1g2.filter(e => e.b === i).map(e => e.c), P.g2out[i]]
    return P.g2out
  }

  function desenhar(tm: number) {
    ctx.drawImage(fundo, 0, 0, W, H)
    const { panels, P, hub } = geo
    // tudo vai para a camada de linhas; cada curva pulsa, troca de cor e balança no próprio ritmo
    const g = lctx
    g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'lighter'
    const vivo = fase === 'semanas' || fase === 'saida' ? 1.3 : 1, k = hov ? 0.3 : 1
    const fim = fase === 'saida' || fase === 'pronto' ? 1.4 : 0.7
    const pulso = (c: Curva) => 0.45 + 0.9 * (0.5 + 0.5 * Math.sin(tm * 1.7 + c.f))
    const tinge = (w: number, c: Curva) => corPeso(w * Math.cos(tm * 0.5 + c.f))
    P.inHub.forEach((c, i) => traco(g, c, '240,236,225', k * vivo * pulso(c) * (0.16 + 0.34 * ativ.in[i]), 1.1, tm))
    P.hubG1.forEach((c, j) => traco(g, c, tinge(S1[j] * 1.6, c), k * vivo * pulso(c) * (0.18 + 0.38 * ativ.g1[j]), 1.1, tm))
    P.g1g2.forEach(e => traco(g, e.c, tinge(W2[e.a][e.b], e.c), k * vivo * pulso(e.c) * (0.06 + 0.16 * ativ.g1[e.a] * Math.abs(W2[e.a][e.b])), 1, tm))
    P.g2out.forEach((c, j) => traco(g, c, tinge(W3[j], c), k * pulso(c) * (0.14 + 0.34 * ativ.g2[j] * fim), 1.1, tm))
    const gr = g.createRadialGradient(hub[0], hub[1], 0, hub[0], hub[1], 34)
    gr.addColorStop(0, `rgba(255,255,255,${0.55 * k + 0.25})`); gr.addColorStop(1, 'rgba(255,255,255,0)')
    g.fillStyle = gr; g.fillRect(hub[0] - 34, hub[1] - 34, 68, 68)
    if (hov) destaques().forEach(c => traco(g, c, '255,255,255', 0.85, 1.3, tm))
    // pulsos: ponto com rastro curto
    particulas.forEach(p => {
      for (let s = 0; s < 4; s++) {
        const t = p.t - s * 0.018; if (t < 0) break
        const [x, y] = at(p.c, t)
        g.fillStyle = `rgba(${p.cor},${(0.95 - p.t * 0.4) * (1 - s * 0.25)})`
        g.beginPath(); g.arc(x, y, 1.9 - s * 0.35, 0, 7); g.fill()
      }
    })
    g.globalCompositeOperation = 'source-over'
    // brilho: cópia desfocada em meia resolução somada por baixo das linhas nítidas
    gctx.clearRect(0, 0, W / 2, H / 2); gctx.filter = 'blur(3px)'; gctx.drawImage(lc, 0, 0, W / 2, H / 2); gctx.filter = 'none'
    ctx.globalCompositeOperation = 'lighter'
    ctx.drawImage(gc, 0, 0, W, H); ctx.drawImage(gc, 0, 0, W, H); ctx.drawImage(lc, 0, 0, W, H)
    ctx.globalCompositeOperation = 'source-over'

    // painéis
    panels.forEach(pn => {
      const [x, y, w, h] = pn.rect, ativo = sel === pn.id
      ctx.fillStyle = 'rgba(15,19,17,0.35)'; ctx.strokeStyle = ativo ? 'rgba(124,232,196,0.8)' : 'rgba(124,232,196,0.28)'
      ctx.lineWidth = ativo ? 1.4 : 1; roundRect(x, y, w, h, 6); ctx.fill(); ctx.stroke()
      ctx.font = `500 12px ${MONO}`; ctx.textBaseline = 'alphabetic'
      ctx.fillStyle = COR.texto; ctx.fillText(pn.titulo, x + 8, pn.head)
      ctx.fillStyle = '#7ce8c4'; ctx.font = `11px ${MONO}`
      ctx.fillText(`Neurônios: ${pn.n}`, x + 8, pn.head + 15)
      ctx.fillStyle = '#e5484d'
      ctx.fillText(pn.id === 'in' ? 'Ativação: —' : 'Ativação: ' + (pn.id === 'out' ? 'sigmoide' : 'tanh'), x + 8, pn.head + 30)
      if (pn.id === 'g1' || pn.id === 'g2') laco(x + w - 18, pn.head - 4, tm, fase === 'semanas')
      pn.ys.forEach((ny, i) => {
        const a = pn.id === 'in' ? ativ.in[i] : pn.id === 'out' ? ativ.out[0] : ativ[pn.id][i]
        const cor = pn.id === 'in' ? GRUPO_COR[ENTRADAS[i][1]] : pn.id === 'out' ? '#e5484d' : COR.destaqueHover
        const r = pn.id === 'out' ? 9 : 3.2
        if (a > 0.05) { ctx.fillStyle = hexA(cor, 0.25 * a); ctx.beginPath(); ctx.arc(pn.x, ny, r + 6 * a, 0, 7); ctx.fill() }
        ctx.fillStyle = a > 0.05 ? cor : hexA(cor, 0.45); ctx.beginPath(); ctx.arc(pn.x, ny, r, 0, 7); ctx.fill()
        const este = hov?.l === pn.id && hov.i === i
        if (este) { ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(pn.x, ny, r + 3.5, 0, 7); ctx.stroke() }
        if (pn.id === 'in') {
          ctx.fillStyle = este ? '#fff' : 'rgba(239,237,230,0.72)'; ctx.font = (este ? '600 ' : '') + '10.5px Inter, sans-serif'
          ctx.textAlign = 'right'; ctx.fillText(ENTRADAS[i][0], pn.x - 10, ny + 3.5); ctx.textAlign = 'left'
        }
      })
      if (pn.mostra < pn.n) { ctx.fillStyle = COR.textoFraco; ctx.font = `10px ${MONO}`; ctx.fillText(`${pn.mostra} de ${pn.n}`, x + 8, y + h - 6) }
      if (pn.id === 'out') {
        ctx.fillStyle = COR.texto; ctx.font = '11px Inter, sans-serif'; ctx.textAlign = 'center'
        ctx.fillText('probabilidade', pn.x, pn.ys[0] + 28); ctx.fillText('de surto (t+2)', pn.x, pn.ys[0] + 42)
        if (fase === 'pronto') { ctx.font = '600 15px Inter, sans-serif'; ctx.fillText(pct(CIDADES[cidade].prob), pn.x, pn.ys[0] - 18) }
        ctx.textAlign = 'left'
      }
    })
    // rótulo da semana sendo lida
    ctx.fillStyle = COR.textoSuave; ctx.font = `12px ${MONO}`
    const s = CIDADES[cidade].serie[Math.max(0, semana)]
    ctx.fillText(fase === 'semanas' ? `lendo semana ${semana + 1} de 8 · SE ${s[0]}/2026` : '8 semanas lidas · estado final → saída', 16, 26)
    if (hov) dica()
  }

  function dica() {
    const pn = geo.panels.find(p => p.id === hov!.l)!, y = pn.ys[hov!.i], c = CIDADES[cidade]
    const n2 = (v: number) => v.toLocaleString('pt-BR', { maximumFractionDigits: 2 })
    let l1: string, l2: string
    if (hov!.l === 'in') {
      const [nome, g] = ENTRADAS[hov!.i], s = c.serie[Math.max(0, semana)]
      l1 = nome
      l2 = hov!.i === 3 ? `SE ${s[0]}/2026: ${s[1]} casos` : `${g} · valor ${n2(ativ.in[hov!.i])} (escala 0–1) → 64 neurônios`
    } else if (hov!.l === 'out') {
      l1 = 'probabilidade de surto (t+2)'; l2 = fase === 'pronto' ? `${pct(c.prob)} · recebe 64 neurônios` : 'calculando…'
    } else {
      l1 = `${pn.titulo} · neurônio ${Math.round((hov!.i * 63) / 23) + 1} de 64`
      l2 = `memória ${n2(ativ[hov!.l][hov!.i])} · ${hov!.l === 'g1' ? 'recebe 33 entradas, envia a 64' : 'recebe 64, envia à saída'}`
    }
    ctx.font = '600 12px Inter, sans-serif'; const w1 = ctx.measureText(l1).width
    ctx.font = `11px ${MONO}`; const w = Math.max(w1, ctx.measureText(l2).width) + 20
    let x = hov!.l === 'out' ? pn.x - w - 16 : pn.x + 16
    const yy = Math.max(8, Math.min(H - 52, y - 22))
    if (x + w > W - 8) x = pn.x - w - 16
    ctx.fillStyle = 'rgba(9,12,10,0.94)'; ctx.strokeStyle = 'rgba(255,255,255,0.5)'; ctx.lineWidth = 1
    roundRect(x, yy, w, 44, 6); ctx.fill(); ctx.stroke()
    ctx.fillStyle = '#fff'; ctx.font = '600 12px Inter, sans-serif'; ctx.fillText(l1, x + 10, yy + 18)
    ctx.fillStyle = '#7ce8c4'; ctx.font = `11px ${MONO}`; ctx.fillText(l2, x + 10, yy + 34)
  }
  function laco(x: number, y: number, tm: number, on: boolean) {
    ctx.save(); ctx.strokeStyle = on ? 'rgba(124,232,196,0.95)' : 'rgba(124,232,196,0.4)'; ctx.lineWidth = 1.3
    const a0 = on ? tm * 4 : 0
    ctx.beginPath(); ctx.arc(x, y, 6, a0, a0 + Math.PI * 1.6); ctx.stroke()
    const ex = x + 6 * Math.cos(a0 + Math.PI * 1.6), ey = y + 6 * Math.sin(a0 + Math.PI * 1.6)
    ctx.beginPath(); ctx.arc(ex, ey, 1.6, 0, 7); ctx.fillStyle = ctx.strokeStyle; ctx.fill(); ctx.restore()
  }
  function roundRect(x: number, y: number, w: number, h: number, r: number) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r)
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath()
  }

  // ── mouse ──
  const ponto = (e: PointerEvent | MouseEvent) => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] }
  const painelEm = (x: number, y: number, folga = 0) =>
    geo.panels.find(p => x >= p.rect[0] - folga && x <= p.rect[0] + p.rect[2] + folga && y >= p.rect[1] && y <= p.rect[1] + p.rect[3])
  const aoMover = (e: PointerEvent) => {
    const [x, y] = ponto(e), p = painelEm(x, y, 8)
    hov = null
    if (p) {
      let i = 0; p.ys.forEach((ny, j) => { if (Math.abs(ny - y) < Math.abs(p.ys[i] - y)) i = j })
      const lim = p.ys.length > 1 ? (p.ys[1] - p.ys[0]) / 2 + 1 : 30
      if (Math.abs(p.ys[i] - y) <= lim) hov = { l: p.id, i }
    }
    cv.style.cursor = p ? 'pointer' : 'default'
  }
  const aoSair = () => { hov = null }
  const aoClicar = (e: MouseEvent) => { const [x, y] = ponto(e), p = painelEm(x, y); if (p) selecionar(p.id) }
  function selecionar(id: CamadaId) { sel = id; ev.aoSelecionar(id) }

  cv.addEventListener('pointermove', aoMover)
  cv.addEventListener('pointerleave', aoSair)
  cv.addEventListener('click', aoClicar)
  window.addEventListener('resize', layout)

  layout()
  // estado inicial completo: a última semana já lida e o resultado
  for (let k = 0; k < 8; k++) passoGRU(entradasDaSemana(k))
  ativ.in = entradasDaSemana(7); semana = 7; ativ.out[0] = 1
  raf = requestAnimationFrame(loop)

  return {
    iniciar,
    selecionar,
    pausar: (p: boolean) => { pausado = p },
    setCidade: (c: string) => { cidade = c; iniciar() },
    destruir: () => {
      cancelAnimationFrame(raf); timers.forEach(clearTimeout)
      cv.removeEventListener('pointermove', aoMover); cv.removeEventListener('pointerleave', aoSair)
      cv.removeEventListener('click', aoClicar); window.removeEventListener('resize', layout)
    },
  }
}
