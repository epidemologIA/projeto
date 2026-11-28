import 'leaflet/dist/leaflet.css'

import type { Feature, Geometry } from 'geojson'
import L, { type PathOptions } from 'leaflet'
import { memo, useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from 'react'
import { GeoJSON, MapContainer, Pane, Polygon, TileLayer, useMap, ZoomControl } from 'react-leaflet'
import { useSearchParams } from 'react-router-dom'
import { GraficoSerie } from '../components/Grafico'
import { Abas, Linha } from '../components/ui'
import { DOENCAS, type Doenca } from '../config'
import {
  estados as listarEstados,
  malhaBrasil,
  malhaEstados,
  malhaMunicipios,
  municipios as listarMunicipios,
  type EstadoInfo,
  type Malha,
} from '../lib/geo'
import {
  ANO_ATUAL,
  ANOS,
  formatarPct,
  nivel,
  NIVEIS,
  rotuloSemana,
  serie,
  serieReferencia,
  sinais,
  ultimaSemana,
  variacao,
} from '../lib/risco'
import { ufDoVisitante } from '../lib/localizacao'
import { alfa, COR } from '../tema'

type Aba = 'geral' | 'serie' | 'ranking'
interface Regiao {
  id: string
  nome: string
}

// Basemap de satélite (Esri, sem chave), escurecido pela opacidade da camada
const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services'
const TILE_ATTR = 'Imagens &copy; Esri, Maxar, Earthstar Geographics'
const RENDERER = L.canvas({ padding: 0.3, tolerance: 2 })
const RENDERER_MASCARA = L.canvas({ padding: 0.3, pane: 'mascara' })
const LIMITE_RANKING = 60

// Só o Brasil: o mapa não sai deste retângulo e os tiles só são pedidos dentro dele.
const LIMITES_BRASIL = L.latLngBounds([-34.8, -75.0], [6.5, -28.6])
const LIMITES_NAVEGACAO = LIMITES_BRASIL.pad(0.15)
// Retângulo "mundo" da máscara (o contorno do Brasil vira um buraco nele)
const MUNDO: L.LatLngTuple[] = [
  [-85, -180],
  [-85, 180],
  [85, 180],
  [85, -180],
]

type Base = 'satelite' | 'simples'
const CHAVE_BASE = 'epidemia:mapa-base'

export default function Mapa() {
  const [params, setParams] = useSearchParams()
  const doenca = (params.get('doenca') as Doenca) in DOENCAS ? (params.get('doenca') as Doenca) : 'dengue'
  const uf = params.get('uf') ?? ''

  const [ano, setAno] = useState(ANO_ATUAL)
  const [semana, setSemana] = useState(() => ultimaSemana(ANO_ATUAL))
  const [anosComp, setAnosComp] = useState(3)
  const [tocando, setTocando] = useState(false)
  const [aba, setAba] = useState<Aba>('geral')
  const [municipioSel, setMunicipioSel] = useState<Regiao | null>(null)
  const [base, setBase] = useState<Base>(() =>
    localStorage.getItem(CHAVE_BASE) === 'simples' ? 'simples' : 'satelite',
  )
  useEffect(() => localStorage.setItem(CHAVE_BASE, base), [base])

  const [malhaUF, setMalhaUF] = useState<Malha | null>(null)
  const [infoUF, setInfoUF] = useState<Map<string, EstadoInfo>>(new Map())
  const [malhaMun, setMalhaMun] = useState<Malha | null>(null)
  const [nomesMun, setNomesMun] = useState<Map<string, string>>(new Map())
  const [erroGeo, setErroGeo] = useState(false)
  const [mascara, setMascara] = useState<L.LatLngTuple[][] | null>(null)

  const ultima = ultimaSemana(ano)

  // ---- abre no estado do visitante (pelo IP) ----
  // Só na primeira abertura do mapa na sessão e só se a URL não pedir outro estado.
  // Se não der para descobrir, ou for fora do Brasil, fica no mapa do Brasil inteiro.
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get('uf')) return
    let ativo = true
    ufDoVisitante().then((sigla) => {
      if (!ativo || !sigla) return
      setParams(
        (atual) => {
          if (atual.get('uf')) return atual // a pessoa já escolheu um estado enquanto carregava
          const p = new URLSearchParams(atual)
          p.set('uf', sigla)
          return p
        },
        { replace: true },
      )
    })
    return () => {
      ativo = false
    }
  }, [setParams])

  // ---- carregamento de malhas ----
  useEffect(() => {
    malhaBrasil()
      .then((m) => {
        // anel externo de cada polígono do país vira um buraco na máscara
        const buracos: L.LatLngTuple[][] = []
        for (const f of m.features) {
          const g = f.geometry
          const poligonos = g.type === 'MultiPolygon' ? g.coordinates : g.type === 'Polygon' ? [g.coordinates] : []
          for (const p of poligonos) buracos.push(p[0].map(([lng, lat]) => [lat, lng] as L.LatLngTuple))
        }
        setMascara(buracos)
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    Promise.all([malhaEstados(), listarEstados()])
      .then(([m, info]) => {
        setMalhaUF(m)
        setInfoUF(new Map(info.map((e) => [String(e.id), e])))
      })
      .catch(() => setErroGeo(true))
  }, [])

  useEffect(() => {
    setMunicipioSel(null)
    setMalhaMun(null)
    if (!uf) return
    let ativo = true
    Promise.all([malhaMunicipios(uf), listarMunicipios(uf)])
      .then(([m, nomes]) => {
        if (!ativo) return
        setMalhaMun(m)
        setNomesMun(new Map(nomes.map((n) => [String(n.id), n.nome])))
      })
      .catch(() => ativo && setErroGeo(true))
    return () => {
      ativo = false
    }
  }, [uf])

  // ---- linha do tempo ----
  useEffect(() => {
    if (semana > ultima) setSemana(ultima)
  }, [ultima, semana])

  useEffect(() => {
    if (!tocando) return
    const t = setInterval(() => {
      setSemana((s) => {
        if (s >= ultima) {
          setTocando(false)
          return s
        }
        return s + 1
      })
    }, 550)
    return () => clearInterval(t)
  }, [tocando, ultima])

  // ---- região em foco ----
  const estadoAtual = useMemo(
    () => [...infoUF.values()].find((e) => e.sigla === uf),
    [infoUF, uf],
  )
  const regiao: Regiao = useMemo(
    () =>
      municipioSel
        ? municipioSel
        : estadoAtual
          ? { id: String(estadoAtual.id), nome: estadoAtual.nome }
          : { id: 'BR', nome: 'Brasil' },
    [municipioSel, estadoAtual],
  )

  const filhos: Regiao[] = useMemo(() => {
    if (uf && malhaMun) {
      return malhaMun.features.map((f) => ({
        id: f.properties.codarea,
        nome: nomesMun.get(f.properties.codarea) ?? f.properties.codarea,
      }))
    }
    if (!uf && malhaUF) {
      return malhaUF.features.map((f) => ({
        id: f.properties.codarea,
        nome: infoUF.get(f.properties.codarea)?.nome ?? f.properties.codarea,
      }))
    }
    return []
  }, [uf, malhaMun, nomesMun, malhaUF, infoUF])

  // Variação por região com cache: o mapa, o painel e o ranking consultam as mesmas
  // regiões várias vezes por renderização — calcula cada uma só uma vez por semana.
  const varDe = useMemo(() => {
    const cache = new Map<string, number>()
    return (id: string) => {
      let v = cache.get(id)
      if (v === undefined) {
        v = variacao(id, doenca, ano, semana, anosComp)
        cache.set(id, v)
      }
      return v
    }
  }, [doenca, ano, semana, anosComp])

  // O painel lateral acompanha a semana com prioridade baixa: enquanto o slider é
  // arrastado ou a animação toca, o mapa atualiza primeiro e o painel em seguida.
  const semanaPainel = useDeferredValue(semana)
  const varDePainel = useMemo(() => {
    const cache = new Map<string, number>()
    return (id: string) => {
      let v = cache.get(id)
      if (v === undefined) {
        v = variacao(id, doenca, ano, semanaPainel, anosComp)
        cache.set(id, v)
      }
      return v
    }
  }, [doenca, ano, semanaPainel, anosComp])

  const irParaUF = (sigla: string) => {
    const p = new URLSearchParams(params)
    if (sigla) p.set('uf', sigla)
    else p.delete('uf')
    setParams(p)
  }
  const trocarDoenca = (d: Doenca) => {
    const p = new URLSearchParams(params)
    p.set('doenca', d)
    setParams(p, { replace: true })
  }

  const selecionarFilho = (r: Regiao) => {
    if (uf) setMunicipioSel(r)
    else irParaUF(infoUF.get(r.id)?.sigla ?? '')
  }
  const refSelecionar = useRef(selecionarFilho)
  refSelecionar.current = selecionarFilho
  const onFilho = useCallback((r: Regiao) => refSelecionar.current(r), [])

  return (
    <main className="relative h-full overflow-hidden">
      <MapContainer
        center={[-14.5, -53]}
        zoom={4}
        minZoom={4}
        maxBounds={LIMITES_NAVEGACAO}
        maxBoundsViscosity={1}
        zoomControl={false}
        className="absolute inset-0 z-0"
        attributionControl
        // Canvas em vez de SVG: um único elemento para centenas de municípios
        preferCanvas
        renderer={RENDERER}
        // sem fade por tile: cada tile que chega viraria uma animação de opacidade
        fadeAnimation={false}
      >
        {base === 'satelite' && (
          <TileLayer
            url={`${ESRI}/World_Imagery/MapServer/tile/{z}/{y}/{x}`}
            attribution={TILE_ATTR}
            // escurece via opacidade sobre o fundo preto (filtro CSS repinta a camada a cada quadro)
            opacity={0.36}
            // Resolução reduzida: cada tile de 256 px é exibido como 512 px (um nível de zoom
            // abaixo), então o mapa pede ~4x menos imagens. Acima do zoom 13 só amplia o que já tem.
            tileSize={512}
            zoomOffset={-1}
            maxNativeZoom={13}
            bounds={LIMITES_BRASIL}
            updateWhenZooming={false}
            updateWhenIdle
            keepBuffer={2}
          />
        )}
        {malhaUF && (
          <CamadaRegioes
            key="uf"
            malha={malhaUF}
            interativa={!uf}
            esmaecida={!!uf}
            nome={(id) => infoUF.get(id)?.nome ?? id}
            variacao={varDe}
            selecionado={null}
            onClick={(id) => irParaUF(infoUF.get(id)?.sigla ?? '')}
          />
        )}
        {uf && malhaMun && (
          <CamadaRegioes
            key={`mun-${uf}`}
            malha={malhaMun}
            interativa
            esmaecida={false}
            nome={(id) => nomesMun.get(id) ?? id}
            variacao={varDe}
            selecionado={municipioSel?.id ?? null}
            onClick={(id) => setMunicipioSel({ id, nome: nomesMun.get(id) ?? id })}
          />
        )}
        {base === 'satelite' && (
          <Pane name="rotulos" style={{ zIndex: 450, pointerEvents: 'none' }}>
            <TileLayer
              url={`${ESRI}/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`}
              opacity={0.55}
              bounds={LIMITES_BRASIL}
              updateWhenZooming={false}
              updateWhenIdle
            />
          </Pane>
        )}
        {/* máscara: cobre tudo fora do Brasil (acima dos tiles e rótulos, abaixo dos painéis) */}
        {mascara && (
          <Pane name="mascara" style={{ zIndex: 460, pointerEvents: 'none' }}>
            <Polygon
              positions={[MUNDO, ...mascara]}
              pathOptions={{ fillColor: COR.fundo, fillOpacity: 1, stroke: true, color: alfa(COR.texto, 0.35), weight: 1 }}
              interactive={false}
              renderer={RENDERER_MASCARA}
            />
          </Pane>
        )}
        <Enquadrar malha={uf ? malhaMun : malhaUF} />
        <ZoomControl position="bottomright" />
      </MapContainer>

      {/* ---------- base do mapa ---------- */}
      <div className="painel absolute right-4 top-[72px] z-[500] flex p-1 text-[12px] font-medium">
        {(
          [
            ['satelite', 'Satélite'],
            ['simples', 'Simples'],
          ] as [Base, string][]
        ).map(([id, rotulo]) => (
          <button
            key={id}
            onClick={() => setBase(id)}
            aria-pressed={base === id}
            className={`rounded-[8px] px-3 py-1.5 transition-colors ${
              base === id ? 'bg-white/12 text-ink' : 'text-muted hover:text-ink'
            }`}
          >
            {rotulo}
          </button>
        ))}
      </div>

      {/* ---------- painel lateral ---------- */}
      <aside className="painel absolute bottom-24 left-4 top-[72px] z-[500] flex w-[360px] flex-col overflow-hidden">
        <div className="px-5 pt-4">
          <Migalhas
            uf={estadoAtual?.sigla}
            municipio={municipioSel?.nome}
            onBrasil={() => irParaUF('')}
            onUF={() => setMunicipioSel(null)}
          />
          <div className="mt-3 flex gap-1.5">
            {(Object.keys(DOENCAS) as Doenca[]).map((d) => (
              <button
                key={d}
                onClick={() => trocarDoenca(d)}
                className={`rounded-full border px-3 py-1 text-[12px] font-medium transition-colors ${
                  d === doenca
                    ? 'border-accent bg-accent/15 text-accent-text'
                    : 'border-white/12 text-muted hover:text-ink'
                }`}
              >
                {DOENCAS[d].nome}
              </button>
            ))}
          </div>
          <div className="rotulo mt-4 text-accent-text">Análise de {DOENCAS[doenca].nome.toLowerCase()}</div>
          <h1 className="mt-1.5 text-[28px] font-light leading-tight">{regiao.nome}</h1>
        </div>

        <div className="mt-3 px-5">
          <Abas<Aba>
            abas={[
              ['geral', 'Visão geral'],
              ['serie', 'Série'],
              ['ranking', 'Ranking'],
            ]}
            ativa={aba}
            onChange={setAba}
          />
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 pb-5 pt-4">
          {erroGeo && (
            <p className="mb-3 text-[12px] text-alert">
              Não foi possível carregar as malhas do IBGE. Verifique a conexão.
            </p>
          )}
          <ConteudoPainel
            aba={aba}
            regiao={regiao}
            doenca={doenca}
            ano={ano}
            semana={semanaPainel}
            ultima={ultima}
            anosComp={anosComp}
            filhos={filhos}
            varDe={varDePainel}
            onFilho={onFilho}
            vazio={!!municipioSel}
          />
        </div>
        <div className="rotulo border-t border-white/10 px-5 py-2.5 text-[10px] text-faint">
          Dados simulados para demonstração · modelo em desenvolvimento
        </div>
      </aside>

      {/* ---------- linha do tempo ---------- */}
      <div className="painel absolute bottom-4 left-4 right-4 z-[500] flex flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
        <button
          onClick={() => {
            if (!tocando && semana >= ultima) setSemana(1)
            setTocando((t) => !t)
          }}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-accent text-white hover:bg-accent-hover"
          aria-label={tocando ? 'Pausar' : 'Reproduzir evolução'}
        >
          {tocando ? (
            <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><rect x="2" y="1" width="3" height="10" /><rect x="7" y="1" width="3" height="10" /></svg>
          ) : (
            <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><path d="M2.5 1v10l8.5-5z" /></svg>
          )}
        </button>
        <div className="w-[150px] shrink-0 text-[13px] font-semibold tabular-nums">{rotuloSemana(ano, semana)}</div>
        <input
          type="range"
          className="timeline min-w-[200px] flex-1"
          min={1}
          max={ultima}
          value={semana}
          onChange={(e) => {
            setTocando(false)
            setSemana(Number(e.target.value))
          }}
          aria-label="Semana epidemiológica"
        />
        <label className="flex items-center gap-2 text-[12px] text-muted">
          Ano
          <select className="campo w-auto py-1.5 text-[13px]" value={ano} onChange={(e) => setAno(Number(e.target.value))}>
            {ANOS.slice(1).map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 text-[12px] text-muted">
          Comparar com
          <select className="campo w-auto py-1.5 text-[13px]" value={anosComp} onChange={(e) => setAnosComp(Number(e.target.value))}>
            {[1, 2, 3, 5].map((n) => (
              <option key={n} value={n}>{n === 1 ? 'ano anterior' : `média de ${n} anos`}</option>
            ))}
          </select>
        </label>
        <Legenda />
      </div>
    </main>
  )
}

// ---------------------------------------------------------------------------

const ConteudoPainel = memo(function ConteudoPainel({
  aba,
  regiao,
  doenca,
  ano,
  semana,
  ultima,
  anosComp,
  filhos,
  varDe,
  onFilho,
  vazio,
}: {
  aba: Aba
  regiao: Regiao
  doenca: Doenca
  ano: number
  semana: number
  ultima: number
  anosComp: number
  filhos: Regiao[]
  varDe: (id: string) => number
  onFilho: (r: Regiao) => void
  vazio: boolean
}) {
  const atual = useMemo(() => serie(regiao.id, doenca, ano), [regiao.id, doenca, ano])
  const referencia = useMemo(
    () => serieReferencia(regiao.id, doenca, ano, anosComp),
    [regiao.id, doenca, ano, anosComp],
  )
  if (aba === 'serie')
    return (
      <GraficoSerie
        atual={atual}
        referencia={referencia}
        semana={semana}
        ultima={ultima}
        anosComparacao={anosComp}
      />
    )
  if (aba === 'ranking') return <Ranking filhos={filhos} varDe={varDe} onFilho={onFilho} vazio={vazio} />
  return (
    <VisaoGeral
      regiao={regiao}
      doenca={doenca}
      ano={ano}
      semana={semana}
      anosComp={anosComp}
      filhos={filhos}
      varDe={varDe}
      onFilho={onFilho}
    />
  )
})

function CamadaRegioes({
  malha,
  interativa,
  esmaecida,
  nome,
  variacao: varDe,
  selecionado,
  onClick,
}: {
  malha: Malha
  interativa: boolean
  esmaecida: boolean
  nome: (id: string) => string
  variacao: (id: string) => number
  selecionado: string | null
  onClick: (id: string) => void
}) {
  // refs para que os handlers do Leaflet (registrados uma vez) leiam sempre o valor atual
  const style = useCallback(
    (f?: Feature<Geometry, { codarea: string }>): PathOptions => {
      const id = f?.properties.codarea ?? ''
      const cor = nivel(varDe(id)).cor
      const sel = id === selecionado
      return {
        fillColor: cor,
        fillOpacity: esmaecida ? 0.15 : 0.72,
        color: sel ? COR.destaque : alfa(COR.texto, 0.3),
        weight: sel ? 2.5 : esmaecida ? 0.4 : 0.7,
      }
    },
    [varDe, selecionado, esmaecida],
  )
  const ref = useRef({ nome, varDe, onClick, interativa, style })
  ref.current = { nome, varDe, onClick, interativa, style }

  return (
    <GeoJSON
      data={malha}
      attribution="Malhas: IBGE"
      style={style as L.StyleFunction}
      interactive={interativa}
      // simplifica os contornos na tela (menos pontos por quadro)
      {...({ smoothFactor: 1.5 } as object)}
      onEachFeature={(f, layer) => {
        const id = (f.properties as { codarea: string }).codarea
        layer.bindTooltip(
          () => {
            const v = ref.current.varDe(id)
            return `<b>${ref.current.nome(id)}</b><br/><span style="color:${nivel(v).texto}">${nivel(v).rotulo}</span> · ${formatarPct(v)}`
          },
          { sticky: true, className: 'tooltip-regiao', direction: 'top', offset: [0, -8] },
        )
        layer.on({
          click: () => ref.current.interativa && ref.current.onClick(id),
          mouseover: (e) => ref.current.interativa && (e.target as L.Path).setStyle({ weight: 2, color: COR.branco }),
          mouseout: (e) => ref.current.interativa && (e.target as L.Path).setStyle(ref.current.style(f as Feature<Geometry, { codarea: string }>)),
        })
      }}
    />
  )
}

function Enquadrar({ malha }: { malha: Malha | null }) {
  const map = useMap()
  useEffect(() => {
    if (!malha) return
    const b = L.geoJSON(malha).getBounds()
    if (!b.isValid()) return

    const enquadrar = () => {
      const { x: w, y: h } = map.getSize()
      // Sem tamanho ainda (aba oculta, layout montando): tenta de novo quando o mapa redimensionar
      if (w < 50 || h < 50) return false
      // Recuo para o painel lateral e a barra de tempo, proporcional à tela —
      // um recuo maior que o próprio mapa gera coordenadas NaN no Leaflet.
      const esquerda = w > 900 ? 400 : Math.round(w * 0.08)
      const baixo = h > 500 ? 100 : Math.round(h * 0.1)
      map.flyToBounds(b, {
        paddingTopLeft: [esquerda, Math.min(80, h * 0.12)],
        paddingBottomRight: [Math.min(40, w * 0.05), baixo],
        duration: 0.8,
      })
      return true
    }

    if (enquadrar()) return
    const aoRedimensionar = () => {
      if (enquadrar()) map.off('resize', aoRedimensionar)
    }
    map.on('resize', aoRedimensionar)
    return () => {
      map.off('resize', aoRedimensionar)
    }
  }, [malha, map])
  return null
}

function Migalhas({
  uf,
  municipio,
  onBrasil,
  onUF,
}: {
  uf?: string
  municipio?: string
  onBrasil: () => void
  onUF: () => void
}) {
  return (
    <nav className="rotulo flex items-center gap-1.5 text-[11px] text-muted" aria-label="Nível geográfico">
      {uf ? (
        <button className="flex items-center gap-1.5 hover:text-ink" onClick={municipio ? onUF : onBrasil}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5m6-6-6 6 6 6" /></svg>
          Voltar
        </button>
      ) : (
        <span>Visão nacional</span>
      )}
      <span className="ml-auto flex gap-1.5 normal-case tracking-normal">
        <button className="hover:text-ink" onClick={onBrasil}>Brasil</button>
        {uf && (<><span>/</span><button className="hover:text-ink" onClick={onUF}>{uf}</button></>)}
        {municipio && (<><span>/</span><span className="max-w-[110px] truncate text-ink">{municipio}</span></>)}
      </span>
    </nav>
  )
}

function VisaoGeral({
  regiao,
  doenca,
  ano,
  semana,
  anosComp,
  filhos,
  varDe,
  onFilho,
}: {
  regiao: Regiao
  doenca: Doenca
  ano: number
  semana: number
  anosComp: number
  filhos: Regiao[]
  varDe: (id: string) => number
  onFilho: (r: Regiao) => void
}) {
  const v = varDe(regiao.id)
  const n = nivel(v)
  const s = sinais(regiao.id, doenca, ano, semana, anosComp)
  const emAlerta = filhos
    .map((f) => ({ ...f, v: varDe(f.id) }))
    .filter((f) => f.v >= 60)
    .sort((a, b) => b.v - a.v)

  return (
    <div>
      <div className="border-l-2 border-accent pl-4">
        <div className="text-[46px] font-extralight leading-none text-accent-text tabular-nums">{formatarPct(v)}</div>
        <p className="mt-2 text-[13px] leading-snug text-ink/90">
          nos sinais de {DOENCAS[doenca].nome.toLowerCase()} em relação à{' '}
          {anosComp === 1 ? 'mesma semana do ano anterior' : `média dos últimos ${anosComp} anos`}
        </p>
        <span
          className="mt-3 inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold"
          style={{ background: n.cor, color: n.contraste, boxShadow: '0 0 0 1px rgba(255,255,255,.28)' }}
        >
          <i className="h-1.5 w-1.5 rounded-full" style={{ background: n.contraste }} />
          {n.rotulo}
        </span>
      </div>

      <div className="mt-5">
        <Linha rotulo="Buscas">{s.buscas}/100 <span className="text-muted">Google Trends</span></Linha>
        <Linha rotulo="Vendas">
          {formatarPct(s.vendas)} <span className="text-muted">antitérmicos e repelentes</span>
        </Linha>
        <Linha rotulo="Temperatura">{s.temperatura.toFixed(1)} °C <span className="text-muted">INMET</span></Linha>
        <Linha rotulo="Chuva">{s.chuva} mm <span className="text-muted">acumulado 4 sem.</span></Linha>
        <div className="border-t border-white/10" />
      </div>

      {filhos.length > 0 && (
        <div className="mt-5">
          <div className="rotulo mb-2 text-muted">
            {emAlerta.length ? `${emAlerta.length} em alerta` : 'Nenhuma região em alerta'}
          </div>
          {emAlerta.slice(0, 6).map((f) => (
            <button
              key={f.id}
              onClick={() => onFilho(f)}
              className="flex w-full items-center justify-between rounded-md px-2 py-1.5 text-left text-[13px] hover:bg-white/5"
            >
              <span className="flex items-center gap-2">
                <i className="h-2 w-2 rounded-full" style={{ background: nivel(f.v).cor, boxShadow: '0 0 0 1px rgba(255,255,255,.28)' }} />
                {f.nome}
              </span>
              <span className="tabular-nums text-muted">{formatarPct(f.v)}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

function Ranking({
  filhos,
  varDe,
  onFilho,
  vazio,
}: {
  filhos: Regiao[]
  varDe: (id: string) => number
  onFilho: (r: Regiao) => void
  vazio: boolean
}) {
  const [mostrarTodos, setMostrarTodos] = useState(false)
  if (vazio || !filhos.length)
    return <p className="text-[13px] text-muted">Selecione um estado para ver o ranking dos municípios.</p>
  const todos = filhos.map((f) => ({ ...f, v: varDe(f.id) })).sort((a, b) => b.v - a.v)
  const itens = mostrarTodos ? todos : todos.slice(0, LIMITE_RANKING)
  const max = Math.max(...todos.map((i) => Math.abs(i.v)), 1)
  return (
    <>
    <ol className="space-y-1">
      {itens.map((f, i) => (
        <li key={f.id}>
          <button onClick={() => onFilho(f)} className="w-full rounded-md px-2 py-1.5 text-left hover:bg-white/5">
            <div className="flex justify-between text-[13px]">
              <span className="truncate"><span className="mr-2 text-faint tabular-nums">{i + 1}</span>{f.nome}</span>
              <span className="tabular-nums text-muted">{formatarPct(f.v)}</span>
            </div>
            <div className="mt-1 h-1 rounded-full bg-white/5">
              <div className="h-1 rounded-full" style={{ width: `${(Math.max(f.v, 0) / max) * 100}%`, background: nivel(f.v).cor, boxShadow: '0 0 0 1px rgba(255,255,255,.28)' }} />
            </div>
          </button>
        </li>
      ))}
    </ol>
    {todos.length > LIMITE_RANKING && (
      <button className="btn-line mt-3 w-full" onClick={() => setMostrarTodos((v) => !v)}>
        {mostrarTodos ? 'Mostrar menos' : `Mostrar todos (${todos.length})`}
      </button>
    )}
    </>
  )
}

function Legenda() {
  return (
    <div className="ml-auto flex items-center gap-3 text-[11px] text-muted">
      {NIVEIS.map((n) => (
        <span key={n.rotulo} className="flex items-center gap-1.5 whitespace-nowrap">
          <i className="h-2.5 w-2.5 rounded-sm" style={{ background: n.cor, boxShadow: '0 0 0 1px rgba(255,255,255,.28)' }} />
          {n.rotulo}
        </span>
      ))}
    </div>
  )
}
