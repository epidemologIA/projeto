import { useState } from 'react'
import { Link } from 'react-router-dom'
import { DOENCAS, type Doenca } from '../config'
import { Linha } from '../components/ui'

const ORDEM: Doenca[] = ['dengue', 'chikungunya', 'zika']

export default function Inicio() {
  const [ativa, setAtiva] = useState<Doenca>('dengue')

  return (
    <main className="flex h-full flex-col bg-bg px-5 pb-4 pt-[72px]">
      <div className="flex min-h-0 flex-1 flex-col gap-3 sm:flex-row">
        {ORDEM.map((d) => (
          <Cartao key={d} doenca={d} aberto={ativa === d} onAbrir={() => setAtiva(d)} />
        ))}
      </div>
      <footer className="rotulo flex justify-between pt-4 text-faint">
        <span className="hidden md:inline">Passe o mouse sobre uma arbovirose · clique para abrir o mapa</span><span className="md:hidden">Toque em uma arbovirose · depois em Explorar</span>
        <span className="hidden sm:inline">Fontes: SINAN (casos) · NASA POWER (clima) · IBGE</span>
      </footer>
    </main>
  )
}

function Cartao({ doenca, aberto, onAbrir }: { doenca: Doenca; aberto: boolean; onAbrir: () => void }) {
  const info = DOENCAS[doenca]

  return (
    <article
      onMouseEnter={onAbrir}
      onFocus={onAbrir}
      className={`relative flex min-w-0 flex-col overflow-hidden rounded-[14px] border transition-[flex-grow,border-color] duration-500 ${
        aberto ? 'flex-[2.6] border-accent' : 'flex-1 border-white/5'
      }`}
      style={{
        background: `radial-gradient(ellipse at 30% 20%, ${info.matiz} 0%, #0d1210 55%, #090c0a 100%)`,
      }}
    >
      {/* textura de "mapa" */}
      <div
        aria-hidden
        className="absolute inset-0 opacity-[0.12]"
        style={{
          backgroundImage:
            'radial-gradient(circle at 1px 1px, rgba(239,237,230,.5) 1px, transparent 0)',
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
            <h2 className="mb-4 text-[22px] font-light">{info.nome}</h2>
            <Linha rotulo="Sintomas">{info.sintomas}</Linha>
            <Linha rotulo="Medicamentos">{info.medicamentos}</Linha>
            <div className="border-t border-white/10" />
          </div>
        )}
        <Link
          to={`/mapa?doenca=${doenca}`}
          className={`block font-bold uppercase leading-[0.85] tracking-tight transition-colors ${
            aberto ? 'text-[clamp(28px,5.5vw,104px)] break-words text-ink' : 'text-[clamp(20px,2.4vw,48px)] break-all text-faint hover:text-muted'
          }`}
        >
          {info.nome}
        </Link>
      </div>
    </article>
  )
}
