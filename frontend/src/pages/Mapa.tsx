import 'leaflet/dist/leaflet.css'

import type { Feature, Geometry } from 'geojson'
import L, { type PathOptions } from 'leaflet'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { GeoJSON, MapContainer, Pane, Polygon, useMap, ZoomControl } from 'react-leaflet'
import { useSearchParams } from 'react-router-dom'
import { GraficoSerie } from '../components/Grafico'
import { Abas } from '../components/ui'
import { ApiError, mapaApi, type InfoMapa, type NiveisSemana, type PrevisaoRegiao } from '../lib/api'
import {
  estados as listarEstados,
  malhaBrasil,
  malhaEstados,
  malhaMunicipios,
  municipios as listarMunicipios,
  type EstadoInfo,
  type Malha,
} from '../lib/geo'
import { ufDoVisitante } from '../lib/localizacao'
import { NIVEIS, nivelInfo, rotuloSemana, SEM_DADOS, semanaCurta, type Nivel } from '../lib/risco'
import { alfa, COR } from '../tema'

type Aba = 'geral' | 'serie' | 'ranking'
interface Regiao {
  id: string // codarea do IBGE: 2 dígitos (UF) ou 7 dígitos (município)
  nome: string
}

const RENDERER = L.canvas({ padding: 0.3, tolerance: 2 })
const RENDERER_MASCARA = L.canvas({ padding: 0.3, pane: 'mascara' })
const LIMITE_RANKING = 60
const SOMBRA = '0 0 0 1px rgba(255,255,255,.28)'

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


/** Município do IBGE (7 dígitos) → código de 6 dígitos usado pelo modelo. */
const mun6De = (codarea: string) => Number(codarea.slice(0, 6))


export default function Mapa() {
  const [params, setParams] = useSearchParams()
  const uf = params.get('uf') ?? ''

  // altura real da linha do tempo (ela quebra em mais linhas em telas estreitas)
  const refLinha = useRef<HTMLDivElement>(null)
  const [altLinha, setAltLinha] = useState(72)
  useEffect(() => {
    const el = refLinha.current
    if (!el) return
    const ro = new ResizeObserver(() => setAltLinha(el.offsetHeight))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  // celular (< 768 px): painel vira gaveta embaixo do mapa
  const celular = useCelular()
  const [gaveta, setGaveta] = useState(false)

  const [info, setInfo] = useState<InfoMapa | null>(null)
  const [erroApi, setErroApi] = useState('')
  const [idx, setIdx] = useState(-1) // posição na linha do tempo (semanas observadas + previsão)
  const [tocando, setTocando] = useState(false)
  const [aba, setAba] = useState<Aba>('geral')
  const [municipioSel, setMunicipioSel] = useState<Regiao | null>(null)

  const [malhaUF, setMalhaUF] = useState<Malha | null>(null)
  const [infoUF, setInfoUF] = useState<Map<string, EstadoInfo>>(new Map())
  const [malhaMun, setMalhaMun] = useState<Malha | null>(null)
  const [nomesMun, setNomesMun] = useState<Map<string, string>>(new Map())
  const [erroGeo, setErroGeo] = useState(false)
  const [mascara, setMascara] = useState<L.LatLngTuple[][] | null>(null)

  const [nivUF, setNivUF] = useState<NiveisSemana<string> | null>(null)
  const [nivMun, setNivMun] = useState<NiveisSemana<number> | null>(null)
  const [carregandoMun, setCarregandoMun] = useState(false)

  // ---- semanas disponíveis ----
  useEffect(() => {
    let ativo = true
    let timer: ReturnType<typeof setTimeout>
    const carregar = () =>
      mapaApi
        .info()
        .then((i) => {
          if (!ativo) return
          setInfo(i)
          setErroApi('')
        })
        .catch((e) => {
          if (!ativo) return
          setErroApi(e instanceof ApiError ? e.message : 'Erro ao carregar o mapa.')
          timer = setTimeout(carregar, 8000)
        })
    carregar()
    return () => {
      ativo = false
      clearTimeout(timer)
    }
  }, [])

  const linhaTempo = useMemo(() => (info ? [...info.semanas, info.semana_previsao] : []), [info])
  const iPrevisao = linhaTempo.length - 1
  // abre na última semana observada; a previsão é calculada por estado, ao escolher um
  useEffect(() => {
    if (info && idx < 0) setIdx(info.semanas.length - 1)
  }, [info, idx])
  const semana = idx >= 0 ? linhaTempo[idx] : undefined
  const ehPrevisao = idx >= 0 && idx === iPrevisao
  // a cada UF calculada, a visão nacional da previsão ganha mais um estado
  const [ufsPrevistas, setUfsPrevistas] = useState(0)

  // ---- níveis da semana (com cache por semana) ----
  const cache = useRef(new Map<string, NiveisSemana<string> | NiveisSemana<number>>())
  useEffect(() => {
    if (semana === undefined) return
    const chave = `uf:${semana}`
    // na previsão a lista de UFs cresce conforme os estados são calculados: não guarda
    const guardado = ehPrevisao ? undefined : (cache.current.get(chave) as NiveisSemana<string> | undefined)
    if (guardado) return setNivUF(guardado)
    let ativo = true
    mapaApi
      .estados(semana)
      .then((r) => {
        if (!ativo) return
        if (!ehPrevisao) cache.current.set(chave, r)
        setNivUF(r)
      })
      .catch(() => {})
    return () => {
      ativo = false
    }
  }, [semana, ehPrevisao, ufsPrevistas])

  useEffect(() => {
    setNivMun(null)
    setCarregandoMun(false)
    if (semana === undefined || !uf) return
    const chave = `mun:${uf}:${semana}`
    const guardado = cache.current.get(chave) as NiveisSemana<number> | undefined
    if (guardado) return setNivMun(guardado)
    let ativo = true
    setCarregandoMun(true)
    mapaApi
      .municipios(uf, semana)
      .then((r) => {
        if (!ativo) return
        cache.current.set(chave, r)
        setNivMun(r)
        if (r.tipo === 'previsao') setUfsPrevistas((n) => n + 1) // atualiza a cor do estado
      })
      .catch(() => {})
      .finally(() => ativo && setCarregandoMun(false))
    return () => {
      ativo = false
    }
  }, [uf, semana])

  const mapaUF = useMemo(() => new Map(nivUF ? nivUF.regioes.map((r) => [r.codigo, r.nivel]) : []), [nivUF])
  const mapaMun = useMemo(() => new Map(nivMun ? nivMun.regioes.map((r) => [r.codigo, r.nivel]) : []), [nivMun])
  // municípios fora do modelo cujo nível foi estimado pelos vizinhos
  const estimados = useMemo(
    () => new Set(nivMun ? nivMun.regioes.filter((r) => r.estimado).map((r) => r.codigo) : []),
    [nivMun],
  )
  const ehEstimado = useCallback((codarea: string) => codarea.length > 2 && estimados.has(mun6De(codarea)), [estimados])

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
      .then(([m, i]) => {
        setMalhaUF(m)
        setInfoUF(new Map(i.map((e) => [String(e.id), e])))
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

  // ---- linha do tempo: reproduzir ----
  useEffect(() => {
    if (!tocando) return
    const t = setInterval(() => {
      setIdx((i) => {
        if (i >= iPrevisao) {
          setTocando(false)
          return i
        }
        return i + 1
      })
    }, 700)
    return () => clearInterval(t)
  }, [tocando, iPrevisao])

  // ---- nível de cada região ----
  const nivelDe = useCallback(
    (codarea: string): Nivel | undefined =>
      codarea.length <= 2
        ? nivelInfo(mapaUF.get(infoUF.get(codarea)?.sigla ?? ''))
        : nivelInfo(mapaMun.get(mun6De(codarea))),
    [mapaUF, mapaMun, infoUF],
  )

  // ---- região em foco ----
  const estadoAtual = useMemo(() => [...infoUF.values()].find((e) => e.sigla === uf), [infoUF, uf])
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
    if (uf && malhaMun)
      return malhaMun.features.map((f) => ({
        id: f.properties.codarea,
        nome: nomesMun.get(f.properties.codarea) ?? f.properties.codarea,
      }))
    if (!uf && malhaUF)
      return malhaUF.features.map((f) => ({
        id: f.properties.codarea,
        nome: infoUF.get(f.properties.codarea)?.nome ?? f.properties.codarea,
      }))
    return []
  }, [uf, malhaMun, nomesMun, malhaUF, infoUF])

  const irParaUF = (sigla: string) => {
    const p = new URLSearchParams(params)
    if (sigla) p.set('uf', sigla)
    else p.delete('uf')
    setParams(p)
  }
  const selecionarFilho = (r: Regiao) => {
    if (uf) setMunicipioSel(r)
    else irParaUF(infoUF.get(r.id)?.sigla ?? '')
  }

  // a previsão de um estado é calculada na 1ª vez que ele é aberto nessa semana
  const calculando = ehPrevisao && !!uf && carregandoMun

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
      >
        {malhaUF && (
          <CamadaRegioes
            // o Leaflet só lê `interactive` ao criar a camada: recria ao entrar/sair de um estado,
            // senão, quando o mapa abre já num estado, os estados ficam sem clique ao voltar
            key={uf ? 'uf-fundo' : 'uf-interativa'}
            malha={malhaUF}
            interativa={!uf}
            esmaecida={!!uf}
            nome={(id) => infoUF.get(id)?.nome ?? id}
            nivelDe={nivelDe}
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
            nivelDe={nivelDe}
            ehEstimado={ehEstimado}
            selecionado={municipioSel?.id ?? null}
            onClick={(id) => setMunicipioSel({ id, nome: nomesMun.get(id) ?? id })}
          />
        )}
        {/* máscara: cobre tudo fora do Brasil (abaixo dos painéis) */}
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
        <Enquadrar malha={uf ? malhaMun : malhaUF} recuoBaixo={celular ? altLinha + 130 : undefined} />
        {!celular && <ZoomControl position="bottomright" />}
      </MapContainer>

      {/* aviso enquanto a previsão é calculada */}
      {calculando && (
        <div className="painel absolute left-1/2 top-[72px] z-[600] -translate-x-1/2 px-4 py-2.5 text-[13px] md:left-[calc(50%+188px)]">
          Calculando a previsão de {estadoAtual?.nome ?? uf}…
        </div>
      )}

      {/* ---------- painel lateral ---------- */}
      <aside
        className="painel absolute left-2 right-2 z-[500] flex flex-col overflow-hidden md:left-4 md:right-auto md:top-[72px] md:w-[min(360px,calc(100vw-2rem))]"
        style={
          celular
            ? { bottom: altLinha + 16, maxHeight: gaveta ? `calc(100% - ${altLinha + 90}px)` : undefined }
            : { bottom: altLinha + 24 }
        }
      >
        <div className="px-4 pt-3 md:px-5 md:pt-4">
          <Migalhas
            uf={estadoAtual?.sigla}
            municipio={municipioSel?.nome}
            onBrasil={() => irParaUF('')}
            onUF={() => setMunicipioSel(null)}
          />
          <div className="rotulo mt-3 hidden text-accent-text md:mt-4 md:block">Arboviroses · dengue, chikungunya e zika</div>
          <div className="mt-1.5 flex items-center gap-2">
            <h1 className="min-w-0 flex-1 truncate text-[20px] font-light leading-tight md:whitespace-normal md:text-[28px]">
              {regiao.nome}
            </h1>
            {celular && (
              <>
                {regiao.id !== 'BR' && !calculando && <Selo nivel={nivelDe(regiao.id)} estimado={ehEstimado(regiao.id)} />}
                <button
                  onClick={() => setGaveta((v) => !v)}
                  aria-expanded={gaveta}
                  className="btn-line shrink-0 px-2.5 py-1.5 text-[12px]"
                >
                  {gaveta ? 'Fechar' : 'Detalhes'}
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden className={gaveta ? '' : 'rotate-180'}>
                    <path d="m6 9 6 6 6-6" />
                  </svg>
                </button>
              </>
            )}
          </div>
          {celular && !gaveta && <div className="h-3" />}
        </div>

        <div className={`mt-3 px-4 md:px-5 ${celular && !gaveta ? 'hidden' : ''}`}>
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

        <div className={`min-h-0 flex-1 overflow-y-auto px-4 pb-5 pt-4 md:px-5 ${celular && !gaveta ? 'hidden' : ''}`}>
          {(erroGeo || erroApi) && (
            <p className="mb-3 text-[12px] text-alert">
              {erroApi || 'Não foi possível carregar as malhas do IBGE. Verifique a conexão.'}
            </p>
          )}
          {aba === 'geral' && (
            <VisaoGeral
              regiao={regiao}
              semana={semana}
              ehPrevisao={ehPrevisao}
              calculando={calculando}
              semEstado={!uf}
              nivel={regiao.id === 'BR' ? undefined : nivelDe(regiao.id)}
              estimado={ehEstimado(regiao.id)}
              filhos={filhos}
              nivelDe={nivelDe}
              ehEstimado={ehEstimado}
              onFilho={selecionarFilho}
            />
          )}
          {aba === 'serie' && <Serie uf={estadoAtual?.sigla} municipio={municipioSel} />}
          {celular && aba === 'geral' && <Legenda className="mt-5 border-t border-white/10 pt-4" />}
          {aba === 'ranking' && (
            <Ranking filhos={filhos} nivelDe={nivelDe} ehEstimado={ehEstimado} onFilho={selecionarFilho} />
          )}
        </div>
        <div className={`rotulo border-t border-white/10 px-5 py-2.5 text-[10px] text-faint ${celular && !gaveta ? 'hidden' : ''}`}>
          Modelo XGBoost (casos SINAN + clima) · estimativas
        </div>
      </aside>

      {/* ---------- linha do tempo ---------- */}
      <div
        ref={refLinha}
        className="painel absolute bottom-2 left-2 right-2 z-[500] flex flex-wrap items-center gap-x-3 gap-y-2 px-3 py-2.5 md:bottom-4 md:left-4 md:right-4 md:gap-x-5 md:px-4 md:py-3"
      >
        <button
          onClick={() => {
            if (!tocando && idx >= iPrevisao) setIdx(0)
            setTocando((t) => !t)
          }}
          disabled={!info}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-accent text-white hover:bg-accent-hover disabled:opacity-40"
          aria-label={tocando ? 'Pausar' : 'Reproduzir as semanas'}
        >
          {tocando ? (
            <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><rect x="2" y="1" width="3" height="10" /><rect x="7" y="1" width="3" height="10" /></svg>
          ) : (
            <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><path d="M2.5 1v10l8.5-5z" /></svg>
          )}
        </button>
        <div className="min-w-0 flex-1 md:w-[230px] md:flex-none">
          <div className="truncate text-[13px] font-semibold tabular-nums">{semana ? rotuloSemana(semana) : 'Carregando…'}</div>
          <div className={`truncate text-[11px] ${ehPrevisao ? 'text-accent-text' : 'text-muted'}`}>
            {ehPrevisao ? 'Previsão do modelo' : 'Dados observados'}
            {info && <span className="text-faint"> · dados até {semanaCurta(info.ultima_observada)}/{Math.floor(info.ultima_observada / 100)}</span>}
          </div>
        </div>
        <input
          type="range"
          className="timeline order-last w-full md:order-none md:w-auto md:min-w-[200px] md:flex-1"
          min={0}
          max={Math.max(iPrevisao, 0)}
          value={Math.max(idx, 0)}
          disabled={!info}
          onChange={(e) => {
            setTocando(false)
            setIdx(Number(e.target.value))
          }}
          aria-label="Semana epidemiológica"
        />
        <button
          onClick={() => {
            setTocando(false)
            setIdx(iPrevisao)
          }}
          disabled={!info}
          aria-pressed={ehPrevisao}
          title="Previsão do modelo para a semana seguinte aos últimos dados disponíveis"
          className={`btn shrink-0 border ${
            ehPrevisao ? 'border-accent bg-accent/15 text-accent-text' : 'border-white/15 text-ink hover:bg-white/5'
          }`}
        >
          Previsão{info ? ` · ${semanaCurta(info.semana_previsao)}` : ''}
        </button>
        <Legenda className="hidden md:ml-auto md:flex" />
      </div>
    </main>
  )
}

// ---------------------------------------------------------------------------

const semEstimado = () => false

function CamadaRegioes({
  malha,
  interativa,
  esmaecida,
  nome,
  nivelDe,
  ehEstimado = semEstimado,
  selecionado,
  onClick,
}: {
  malha: Malha
  interativa: boolean
  esmaecida: boolean
  nome: (id: string) => string
  nivelDe: (codarea: string) => Nivel | undefined
  ehEstimado?: (codarea: string) => boolean
  selecionado: string | null
  onClick: (id: string) => void
}) {
  const style = useCallback(
    (f?: Feature<Geometry, { codarea: string }>): PathOptions => {
      const id = f?.properties.codarea ?? ''
      const sel = id === selecionado
      return {
        fillColor: nivelDe(id)?.cor ?? SEM_DADOS.cor,
        // estimado pela vizinhança: mesma cor, mais transparente
        fillOpacity: esmaecida ? 0.15 : ehEstimado(id) ? 0.38 : 0.72,
        color: sel ? COR.destaque : alfa(COR.texto, 0.3),
        weight: sel ? 2.5 : esmaecida ? 0.4 : 0.7,
      }
    },
    [nivelDe, ehEstimado, selecionado, esmaecida],
  )
  // refs para que os handlers do Leaflet (registrados uma vez) leiam sempre o valor atual
  const ref = useRef({ nome, nivelDe, ehEstimado, onClick, interativa, style })
  ref.current = { nome, nivelDe, ehEstimado, onClick, interativa, style }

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
            const n = ref.current.nivelDe(id)
            const rotulo = n
              ? `<span style="color:${n.texto}">${n.rotulo}</span>`
              : `<span style="color:${COR.textoSuave}">${SEM_DADOS.rotulo}</span>`
            const obs = n && ref.current.ehEstimado(id)
              ? `<br/><span style="color:${COR.textoSuave};font-size:11px">estimado pela vizinhança</span>`
              : ''
            return `<b>${ref.current.nome(id)}</b><br/>${rotulo}${obs}`
          },
          { sticky: true, className: 'tooltip-regiao', direction: 'top', offset: [0, -8] },
        )
        layer.on({
          click: () => ref.current.interativa && ref.current.onClick(id),
          mouseover: (e) => ref.current.interativa && (e.target as L.Path).setStyle({ weight: 2, color: COR.branco }),
          mouseout: (e) =>
            ref.current.interativa &&
            (e.target as L.Path).setStyle(ref.current.style(f as Feature<Geometry, { codarea: string }>)),
        })
      }}
    />
  )
}

function Enquadrar({ malha, recuoBaixo }: { malha: Malha | null; recuoBaixo?: number }) {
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
      // no celular o recuo de baixo cobre a gaveta + a linha do tempo, sem passar de metade da tela
      const baixo = recuoBaixo ? Math.min(recuoBaixo, Math.round(h * 0.5)) : h > 500 ? 100 : Math.round(h * 0.1)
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
  }, [malha, map, recuoBaixo])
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

function Selo({ nivel, grande, estimado }: { nivel?: Nivel; grande?: boolean; estimado?: boolean }) {
  const cls = grande ? 'px-3.5 py-1.5 text-[15px]' : 'px-2.5 py-0.5 text-[11px]'
  if (!nivel)
    return (
      <span className={`inline-flex items-center rounded-full border border-white/15 font-semibold text-muted ${cls}`}>
        {SEM_DADOS.rotulo}
      </span>
    )
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold ${cls}`}
      style={{ background: nivel.cor, color: nivel.contraste, boxShadow: SOMBRA, opacity: estimado ? 0.6 : 1 }}
      title={estimado ? 'Estimado pela vizinhança' : undefined}
    >
      {nivel.rotulo}
      {estimado && '*'}
    </span>
  )
}

function VisaoGeral({
  regiao,
  semana,
  ehPrevisao,
  calculando,
  semEstado,
  nivel,
  estimado,
  filhos,
  nivelDe,
  ehEstimado,
  onFilho,
}: {
  regiao: Regiao
  semana?: number
  ehPrevisao: boolean
  calculando: boolean
  semEstado: boolean
  nivel?: Nivel
  estimado: boolean
  filhos: Regiao[]
  nivelDe: (codarea: string) => Nivel | undefined
  ehEstimado: (codarea: string) => boolean
  onFilho: (r: Regiao) => void
}) {
  const contagem = new Map<string, number>()
  for (const f of filhos) {
    const n = nivelDe(f.id)
    if (n) contagem.set(n.id, (contagem.get(n.id) ?? 0) + 1)
  }
  const emAlerta = filhos
    .map((f) => ({ ...f, n: nivelDe(f.id) }))
    .filter((f) => f.n && f.n.ordem >= 3)
    .sort((a, b) => b.n!.ordem - a.n!.ordem || a.nome.localeCompare(b.nome))

  return (
    <div>
      <div className="border-l-2 border-accent pl-4">
        <div className="rotulo text-muted">
          {ehPrevisao ? 'Previsão para' : 'Situação em'} {semana ? rotuloSemana(semana) : '—'}
        </div>
        {regiao.id !== 'BR' ? (
          <div className="mt-3">
            {calculando ? (
              <span className="text-[14px] text-muted">Calculando…</span>
            ) : (
              <>
                <Selo nivel={nivel} grande estimado={estimado} />
                <p className="mt-2.5 text-[13px] leading-snug text-ink/85">
                  {nivel ? nivel.descricao : 'O modelo não cobre esta região e não há vizinhos próximos com dados.'}
                </p>
                {estimado && (
                  <p className="mt-1.5 text-[12px] leading-snug text-muted">
                    * Município sem histórico suficiente no modelo: nível estimado pelos municípios vizinhos.
                  </p>
                )}
              </>
            )}
          </div>
        ) : (
          <p className="mt-2 text-[13px] leading-snug text-ink/85">
            {ehPrevisao && semEstado
              ? 'Clique em um estado para calcular a previsão dele. Os estados já calculados aparecem coloridos.'
              : 'Clique em um estado para ver os municípios.'}
          </p>
        )}
      </div>

      {filhos.length > 0 && !calculando && (
        <>
          <div className="mt-5">
            <div className="rotulo mb-2 text-muted">{regiao.id === 'BR' ? 'Estados' : 'Municípios'} por nível</div>
            <div className="flex flex-wrap gap-1.5">
              {[...NIVEIS].reverse().map((n) =>
                contagem.get(n.id) ? (
                  <span key={n.id} className="flex items-center gap-1.5 rounded-full bg-white/5 px-2.5 py-1 text-[12px]">
                    <i className="h-2 w-2 rounded-full" style={{ background: n.cor, boxShadow: SOMBRA }} />
                    {n.rotulo} · {contagem.get(n.id)}
                  </span>
                ) : null,
              )}
            </div>
          </div>

          <div className="mt-5">
            <div className="rotulo mb-2 text-muted">
              {emAlerta.length ? 'Em alerta ou surto' : 'Nenhuma região em alerta ou surto'}
            </div>
            {emAlerta.slice(0, 8).map((f) => (
              <button
                key={f.id}
                onClick={() => onFilho(f)}
                className="flex w-full items-center justify-between gap-2 rounded-md px-2 py-1.5 text-left text-[13px] hover:bg-white/5"
              >
                <span className="truncate">{f.nome}</span>
                <Selo nivel={f.n} estimado={ehEstimado(f.id)} />
              </button>
            ))}
          </div>
        </>
      )}

      <div className="mt-6 text-[11px] leading-relaxed text-faint">
        O nível compara os casos por habitante com o limiar de surto de cada município, calculado pelo
        modelo a partir do histórico. Semanas passadas usam os casos notificados; a previsão é para a
        semana seguinte aos últimos dados disponíveis. Municípios sem histórico suficiente (*) recebem o
        nível médio dos vizinhos com modelo, num raio de 100 km.
      </div>
    </div>
  )
}

function Serie({ uf, municipio }: { uf?: string; municipio: Regiao | null }) {
  const [dados, setDados] = useState<PrevisaoRegiao | null>(null)
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)

  useEffect(() => {
    setDados(null)
    setErro('')
    if (!uf) return
    let ativo = true
    setCarregando(true)
    const pedido = municipio ? mapaApi.previsaoMunicipio(mun6De(municipio.id)) : mapaApi.previsaoEstado(uf)
    pedido
      .then((d) => ativo && setDados(d))
      .catch((e) =>
        ativo &&
        setErro(
          e instanceof ApiError && e.status === 404
            ? 'O modelo não cobre esta região (histórico insuficiente).'
            : 'Não foi possível carregar a série.',
        ),
      )
      .finally(() => ativo && setCarregando(false))
    return () => {
      ativo = false
    }
  }, [uf, municipio])

  if (!uf) return <p className="text-[13px] text-muted">Selecione um estado ou município para ver a série.</p>
  if (carregando) return <p className="text-[13px] text-muted">Carregando série…</p>
  if (erro) return <p className="text-[13px] text-muted">{erro}</p>
  return dados ? <GraficoSerie dados={dados} /> : null
}

function Ranking({
  filhos,
  nivelDe,
  ehEstimado,
  onFilho,
}: {
  filhos: Regiao[]
  nivelDe: (codarea: string) => Nivel | undefined
  ehEstimado: (codarea: string) => boolean
  onFilho: (r: Regiao) => void
}) {
  const [mostrarTodos, setMostrarTodos] = useState(false)
  if (!filhos.length)
    return <p className="text-[13px] text-muted">Selecione um estado para ver o ranking dos municípios.</p>
  const todos = filhos
    .map((f) => ({ ...f, n: nivelDe(f.id) }))
    .filter((f) => f.n)
    .sort((a, b) => b.n!.ordem - a.n!.ordem || a.nome.localeCompare(b.nome))
  const itens = mostrarTodos ? todos : todos.slice(0, LIMITE_RANKING)
  return (
    <>
      <ol className="space-y-0.5">
        {itens.map((f, i) => (
          <li key={f.id}>
            <button
              onClick={() => onFilho(f)}
              className="flex w-full items-center justify-between gap-2 rounded-md px-2 py-1.5 text-left text-[13px] hover:bg-white/5"
            >
              <span className="truncate">
                <span className="mr-2 text-faint tabular-nums">{i + 1}</span>
                {f.nome}
              </span>
              <Selo nivel={f.n} estimado={ehEstimado(f.id)} />
            </button>
          </li>
        ))}
      </ol>
      {todos.length > LIMITE_RANKING && (
        <button className="btn-line mt-3 w-full" onClick={() => setMostrarTodos((v) => !v)}>
          {mostrarTodos ? 'Mostrar menos' : `Mostrar todos (${todos.length})`}
        </button>
      )}
      {filhos.length > todos.length && (
        <p className="mt-3 text-[11px] text-faint">
          {filhos.length - todos.length} sem dados (fora do modelo e sem vizinhos próximos).
        </p>
      )}
    </>
  )
}

function Legenda({ className = '' }: { className?: string }) {
  return (
    <div className={`flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted ${className}`}>
      {NIVEIS.map((n) => (
        <span key={n.id} className="flex items-center gap-1.5 whitespace-nowrap">
          <i className="h-2.5 w-2.5 rounded-sm" style={{ background: n.cor, boxShadow: SOMBRA }} />
          {n.rotulo}
        </span>
      ))}
      <span className="flex items-center gap-1.5 whitespace-nowrap" title="Tom mais claro: estimado pela vizinhança">
        <i className="h-2.5 w-2.5 rounded-sm opacity-50" style={{ background: NIVEIS[2].cor, boxShadow: SOMBRA }} />
        Estimado*
      </span>
      <span className="flex items-center gap-1.5 whitespace-nowrap">
        <i className="h-2.5 w-2.5 rounded-sm" style={{ background: SEM_DADOS.cor, boxShadow: SOMBRA }} />
        {SEM_DADOS.rotulo}
      </span>
    </div>
  )
}

/** true em telas estreitas (< 768 px, o breakpoint `md` do Tailwind). */
function useCelular() {
  const consulta = '(max-width: 767px)'
  const [celular, setCelular] = useState(() => window.matchMedia(consulta).matches)
  useEffect(() => {
    const mq = window.matchMedia(consulta)
    const aoMudar = () => setCelular(mq.matches)
    mq.addEventListener('change', aoMudar)
    return () => mq.removeEventListener('change', aoMudar)
  }, [])
  return celular
}
