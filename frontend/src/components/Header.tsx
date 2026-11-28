import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { MARCA } from '../config'
import { COR } from '../tema'

export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label={`${MARCA.nome} — início`}>
      <svg viewBox="0 0 32 32" className="h-7 w-7" aria-hidden>
        <circle cx="16" cy="16" r="13" fill="none" stroke={COR.destaque} strokeWidth="2.2" />
        <circle cx="16" cy="16" r="7.5" fill="none" stroke={COR.destaque} strokeOpacity=".45" strokeWidth="2" />
        <circle cx="16" cy="16" r="3" fill={COR.destaque} />
      </svg>
      <span className="text-[20px] font-bold tracking-[0.02em]">
        {MARCA.nome.replace(/IA$/, '')}
        <span className="text-accent-text">IA</span>
      </span>
    </Link>
  )
}

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `btn-ghost ${isActive ? 'bg-white/10' : ''}`

function MenuWhatsApp() {
  const [aberto, setAberto] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const { pathname } = useLocation()

  useEffect(() => setAberto(false), [pathname])
  useEffect(() => {
    const fechar = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setAberto(false)
    }
    document.addEventListener('mousedown', fechar)
    return () => document.removeEventListener('mousedown', fechar)
  }, [])

  return (
    <div ref={ref} className="relative">
      <button
        className={`btn-ghost ${pathname.startsWith('/whatsapp') ? 'bg-white/10' : ''}`}
        onClick={() => setAberto((v) => !v)}
        aria-expanded={aberto}
        aria-haspopup="menu"
      >
        WhatsApp
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>
      {aberto && (
        <div role="menu" className="painel absolute right-0 top-full mt-2 w-60 overflow-hidden p-1.5">
          <a
            role="menuitem"
            href={MARCA.whatsapp}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => setAberto(false)}
            className="block rounded-md px-3 py-2.5 hover:bg-white/8"
          >
            <div className="flex items-center gap-1.5 text-[14px] font-medium text-accent-text">
              Conversar no WhatsApp
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden>
                <path d="M7 17 17 7M8 7h9v9" />
              </svg>
            </div>
            <div className="text-[12px] text-muted">Tire dúvidas e receba alertas pelo chat</div>
          </a>
          <div className="mx-3 my-1 border-t border-white/10" />
          <Link role="menuitem" to="/whatsapp/cadastro" className="block rounded-md px-3 py-2.5 hover:bg-white/8">
            <div className="text-[14px] font-medium">Cadastrar</div>
            <div className="text-[12px] text-muted">Receba alertas da sua região</div>
          </Link>
          <Link role="menuitem" to="/whatsapp/consulta" className="block rounded-md px-3 py-2.5 hover:bg-white/8">
            <div className="text-[14px] font-medium">Consultar cadastro</div>
            <div className="text-[12px] text-muted">Alterar ou cancelar alertas</div>
          </Link>
        </div>
      )}
    </div>
  )
}

export function Header() {
  return (
    <header className="pointer-events-none fixed inset-x-0 top-0 z-[1000] flex items-center justify-between px-5 py-3.5">
      <div className="pointer-events-auto">
        <Logo />
      </div>
      <nav className="pointer-events-auto flex items-center gap-1 rounded-[10px] bg-bg/75 p-1">
        <NavLink to="/mapa" className={linkCls}>
          Mapa
        </NavLink>
        <MenuWhatsApp />
        <NavLink to="/farmacias" className={linkCls}>
          Farmácias
        </NavLink>
        <NavLink to="/sobre" className={linkCls}>
          Sobre
        </NavLink>
        <NavLink to="/gerenciar" className={linkCls}>
          Gerenciar
        </NavLink>
        <a href={MARCA.whatsapp} target="_blank" rel="noopener noreferrer" className="btn-accent ml-2">
          Receber alertas
        </a>
      </nav>
    </header>
  )
}
