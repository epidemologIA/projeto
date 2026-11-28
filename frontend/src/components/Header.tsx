import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { MARCA } from '../config'

export function Logo() {
  return (
    <Link to="/" className="flex items-center rounded-[10px] bg-bg/75 px-2 py-1" aria-label={`${MARCA.nome} — início`}>
      {/* logo sem fundo (public/logo.png), exibida sobre o fundo do site */}
      <img src="/logo.png" alt={MARCA.nome} className="h-8 w-auto select-none sm:h-10" draggable={false} />
    </Link>
  )
}

const LINKS: [string, string][] = [
  ['/mapa', 'Mapa'],
  ['/farmacias', 'Farmácias'],
  ['/rede-neural', 'Rede neural'],
  ['/sobre', 'Sobre'],
]

const linkCls = ({ isActive }: { isActive: boolean }) => `btn-ghost ${isActive ? 'bg-white/10' : ''}`

export function Header() {
  const [aberto, setAberto] = useState(false)
  const { pathname } = useLocation()
  const ref = useRef<HTMLDivElement>(null)

  // fecha o menu do celular ao navegar ou ao tocar fora dele
  useEffect(() => setAberto(false), [pathname])
  useEffect(() => {
    if (!aberto) return
    const fechar = (e: PointerEvent) => {
      if (!ref.current?.contains(e.target as Node)) setAberto(false)
    }
    document.addEventListener('pointerdown', fechar)
    return () => document.removeEventListener('pointerdown', fechar)
  }, [aberto])

  return (
    <header className="pointer-events-none fixed inset-x-0 top-0 z-[1000] flex items-center justify-between gap-2 px-3 py-3 sm:px-5 sm:py-3.5">
      <div className="pointer-events-auto flex-none">
        <Logo />
      </div>

      {/* computador/tablet: menu completo */}
      <nav className="pointer-events-auto hidden items-center gap-1 rounded-[10px] bg-bg/75 p-1 md:flex">
        {LINKS.map(([to, rotulo]) => (
          <NavLink key={to} to={to} className={linkCls}>
            {rotulo}
          </NavLink>
        ))}
        <a href={MARCA.whatsapp} target="_blank" rel="noopener noreferrer" className="btn-accent ml-2">
          Receber alertas
        </a>
      </nav>

      {/* celular: botão de menu */}
      <div ref={ref} className="pointer-events-auto relative md:hidden">
        <button
          onClick={() => setAberto((v) => !v)}
          aria-expanded={aberto}
          aria-label={aberto ? 'Fechar menu' : 'Abrir menu'}
          className="flex h-10 w-10 items-center justify-center rounded-[10px] bg-bg/75 text-ink"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
            {aberto ? <path d="M6 6l12 12M18 6 6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
          </svg>
        </button>
        {aberto && (
          <nav className="painel absolute right-0 top-full mt-2 flex w-56 flex-col gap-1 p-2">
            {LINKS.map(([to, rotulo]) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `rounded-md px-3 py-2.5 text-[15px] ${isActive ? 'bg-white/10 text-ink' : 'text-ink/85 hover:bg-white/5'}`
                }
              >
                {rotulo}
              </NavLink>
            ))}
            <a href={MARCA.whatsapp} target="_blank" rel="noopener noreferrer" className="btn-accent mt-1 py-2.5 text-[14px]">
              Receber alertas
            </a>
          </nav>
        )}
      </div>
    </header>
  )
}
