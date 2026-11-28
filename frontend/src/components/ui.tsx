import type { ReactNode } from 'react'

export function Linha({ rotulo, children }: { rotulo: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[90px_minmax(0,1fr)] gap-3 sm:grid-cols-[110px_minmax(0,1fr)] border-t border-white/10 py-2.5 text-[13px]">
      <div className="text-muted">{rotulo}</div>
      <div className="min-w-0 font-medium [overflow-wrap:anywhere]">{children}</div>
    </div>
  )
}

export function Campo({
  rotulo,
  erro,
  dica,
  children,
}: {
  rotulo: string
  erro?: string[]
  dica?: string
  children: ReactNode
}) {
  return (
    <label className="block">
      <span className="rotulo mb-2 block text-muted">{rotulo}</span>
      {children}
      {erro?.length ? (
        <span className="mt-1.5 block text-[12px] text-alert">{erro.join(' ')}</span>
      ) : dica ? (
        <span className="mt-1.5 block text-[12px] text-faint">{dica}</span>
      ) : null}
    </label>
  )
}

export function Aviso({ tipo, children }: { tipo: 'ok' | 'erro'; children: ReactNode }) {
  return (
    <div
      role={tipo === 'erro' ? 'alert' : 'status'}
      className={`rounded-[8px] border px-4 py-3 text-[14px] [overflow-wrap:anywhere] ${
        tipo === 'ok' ? 'border-ok/40 bg-ok/10 text-[#a7d8b5]' : 'border-alert/40 bg-alert/10 text-[#f4a5a7]'
      }`}
    >
      {children}
    </div>
  )
}

export function Abas<T extends string>({
  abas,
  ativa,
  onChange,
}: {
  abas: [T, string][]
  ativa: T
  onChange: (a: T) => void
}) {
  return (
    <div role="tablist" className="flex border-b border-white/10">
      {abas.map(([id, rotulo]) => (
        <button
          key={id}
          role="tab"
          aria-selected={ativa === id}
          onClick={() => onChange(id)}
          className={`rotulo -mb-px flex-1 border-b-2 px-2 py-3 transition-colors ${
            ativa === id ? 'border-accent text-ink' : 'border-transparent text-muted hover:text-ink'
          }`}
        >
          {rotulo}
        </button>
      ))}
    </div>
  )
}

/** Layout das páginas de formulário: título grande à esquerda, conteúdo à direita. */
export function PaginaFormulario({
  rotulo,
  titulo,
  descricao,
  children,
}: {
  rotulo: string
  titulo: ReactNode
  descricao: ReactNode
  children: ReactNode
}) {
  return (
    <main className="min-h-full bg-[radial-gradient(ellipse_at_20%_0%,#18221c_0%,#090c0a_60%)] px-5 pb-16 pt-28">
      <div className="mx-auto grid max-w-6xl gap-12 lg:grid-cols-[1fr_520px]">
        <section className="lg:pt-6">
          <div className="rotulo text-accent-text">{rotulo}</div>
          <h1 className="mt-4 text-[44px] font-light leading-[1.05] tracking-tight sm:text-[56px]">
            {titulo}
          </h1>
          <div className="mt-6 max-w-md text-[16px] leading-relaxed text-muted">{descricao}</div>
        </section>
        <section className="painel p-6 sm:p-8">{children}</section>
      </div>
    </main>
  )
}
