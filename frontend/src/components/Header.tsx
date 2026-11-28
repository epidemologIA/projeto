import { Link, NavLink } from 'react-router-dom'
import { MARCA } from '../config'

export function Logo() {
  return (
    <Link to="/" className="flex items-center rounded-[10px] bg-bg/75 px-2 py-1" aria-label={`${MARCA.nome} — início`}>
      {/* logo sem fundo (public/logo.png), exibida sobre o fundo do site */}
      <img src="/logo.png" alt={MARCA.nome} className="h-10 w-auto select-none" draggable={false} />
    </Link>
  )
}

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `btn-ghost ${isActive ? 'bg-white/10' : ''}`

/** Abre a conversa com o chatbot no WhatsApp (nova aba). */
function LinkWhatsApp() {
  return (
    <a href={MARCA.whatsapp} target="_blank" rel="noopener noreferrer" className="btn-ghost">
      WhatsApp
      <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden>
        <path d="M7 17 17 7M8 7h9v9" />
      </svg>
    </a>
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
        <LinkWhatsApp />
        <NavLink to="/farmacias" className={linkCls}>
          Farmácias
        </NavLink>
        <NavLink to="/rede-neural" className={linkCls}>
          Rede neural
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
