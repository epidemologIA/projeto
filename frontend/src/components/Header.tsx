import { Link, NavLink } from 'react-router-dom'
import { MARCA } from '../config'

export function Logo() {
  return (
    <Link to="/" className="flex items-center rounded-[10px] bg-bg/75 px-2 py-1" aria-label={`${MARCA.nome} — início`}>
      {/* logo sem fundo (public/logo.png), exibida sobre o fundo do site */}
      <img src="/logo.png" alt={MARCA.nome} className="h-8 w-auto select-none sm:h-10" draggable={false} />
    </Link>
  )
}

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `btn-ghost ${isActive ? 'bg-white/10' : ''}`

export function Header() {
  return (
    <header className="pointer-events-none fixed inset-x-0 top-0 z-[1000] flex items-center justify-between gap-2 px-3 py-3.5 sm:px-5">
      <div className="pointer-events-auto flex-none">
        <Logo />
      </div>
      <nav className="pointer-events-auto flex min-w-0 items-center gap-1 overflow-x-auto [scrollbar-width:none] rounded-[10px] bg-bg/75 p-1">
        <NavLink to="/mapa" className={linkCls}>
          Mapa
        </NavLink>
        <NavLink to="/farmacias" className={linkCls}>
          Farmácias
        </NavLink>
        <NavLink to="/rede-neural" className={linkCls}>
          Rede neural
        </NavLink>
        <NavLink to="/sobre" className={linkCls}>
          Sobre
        </NavLink>
        <a href={MARCA.whatsapp} target="_blank" rel="noopener noreferrer" className="btn-accent ml-2 max-md:hidden">
          Receber alertas
        </a>
      </nav>
    </header>
  )
}
