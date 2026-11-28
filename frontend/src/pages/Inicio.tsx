import { useState } from 'react'
import { Link } from 'react-router-dom'
import { DOENCAS, type Doenca } from '../config'
import { Linha } from '../components/ui'
import { ANO_ATUAL, formatarPct, semanaAtual, variacao } from '../lib/risco'

const ORDEM: Doenca[] = ['dengue', 'chikungunya', 'zika']

export default function Inicio() {
  const [ativa, setAtiva] = useState<Doenca>('dengue')

  return (
    <main className="flex h-full flex-col bg-bg px-5 pb-4 pt-[72px]">
      <div className="flex min-h-0 flex-1 gap-3">
        {ORDEM.map((d) => (
          <Cartao key={d} doenca={d} aberto={ativa === d} onAbrir={() => setAtiva(d)} />
        ))}
      </div>
      <footer className="rotulo flex justify-between pt-4 text-faint">
        <span>Passe o mouse sobre uma arbovirose · clique para abrir o mapa</span>
        <span className="hidden sm:inline">Fontes: ANVISA (SNGPC) · INMET · SINAN · Google Trends</span>
      </footer>
    </main>
  )
}

function Cartao({ doenca, aberto, onAbrir }: { doenca: Doenca; aberto: boolean; onAbrir: () => void }) {
  const info = DOENCAS[doenca]
  const v = variacao('BR', doenca, ANO_ATUAL, semanaAtual(), 3)

  return (
    <article
      onMouseEnter={onAbrir}
      onFocus={onAbrir}
      className={`relative flex min-w-0 flex-col overflow-hidden rounded-[14px] border transition-[flex-grow,border-color] duration-500 ${
        aberto ? 'flex-[2.6] border-accent' : 'flex-1 border-white/5'
      }`}
      style={{
        background: `radial-gradient(ellipse at 30% 20%, ${info.matiz} 0%, #1d1452 55%, #1b0f47 100%)`,
      }}
    >
      {/* textura de "mapa" */}
      <div
        aria-hidden
        className="absolute inset-0 opacity-[0.12]"
        style={{
          backgroundImage:
            'radial-gradient(circle at 1px 1px, rgba(220,233,247,.55) 1px, transparent 0)',
          backgroundSize: '18px 18px',
        }}
      />
      <div className="relative flex items-center justify-between p-5">
        <span className={`rotulo truncate ${aberto ? 'text-ink' : 'invisible'}`}>Arbovirose · {info.vetor}</span>
        <Link
          to={`/mapa?doenca=${doenca}`}
          className="shrink-0 border-b-2 border-transparent pb-0.5 text-[14px] font-bold tracking-[0.12em] hover:border-ink"
        >
          EXPLORAR
        </Link>
      </div>

      <div className="relative mt-auto p-5">
        {aberto && (
          <div className="mb-6 max-w-md">
            <h2 className="mb-4 text-[22px] font-light">Sinais de {info.nome.toLowerCase()} no Brasil</h2>
            <Linha rotulo="Agora">
              <span className={v > 20 ? 'text-accent-text' : ''}>{formatarPct(v)}</span>
              <span className="ml-2 text-muted">vs. média dos últimos 3 anos</span>
            </Linha>
            <Linha rotulo="Sintomas">{info.sintomas}</Linha>
            <Linha rotulo="Medicamentos">{info.medicamentos}</Linha>
            <div className="border-t border-white/10" />
          </div>
        )}
        <Link
          to={`/mapa?doenca=${doenca}`}
          className={`block font-bold uppercase leading-[0.85] tracking-tight transition-colors ${
            aberto ? 'text-[clamp(48px,8vw,120px)] text-ink' : 'text-[clamp(20px,2.4vw,48px)] break-all text-faint hover:text-muted'
          }`}
        >
          {info.nome}
        </Link>
      </div>
    </article>
  )
}
