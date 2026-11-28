import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Aviso } from '../components/ui'
import { api, ApiError, type DoencaDetalhe, type Item } from '../lib/api'

/** CRUD de doenças, medicamentos e da associação entre eles. */
export default function Gerenciar() {
  const [doencas, setDoencas] = useState<Item[]>([])
  const [medicamentos, setMedicamentos] = useState<Item[]>([])
  const [selecionada, setSelecionada] = useState<DoencaDetalhe | null>(null)
  const [erro, setErro] = useState('')

  const tratar = (e: unknown) => setErro(e instanceof ApiError ? e.message : 'Erro inesperado.')

  const recarregar = useCallback(async () => {
    try {
      const [d, m] = await Promise.all([api.doencas.listar(), api.medicamentos.listar()])
      setDoencas(d.itens)
      setMedicamentos(m.itens)
      setErro('')
    } catch (e) {
      tratar(e)
    }
  }, [])

  useEffect(() => {
    recarregar()
  }, [recarregar])

  const abrir = async (id: number) => {
    try {
      setSelecionada(await api.doencas.obter(id))
    } catch (e) {
      tratar(e)
    }
  }

  const alternar = async (med: Item, associado: boolean) => {
    if (!selecionada) return
    try {
      if (associado) await api.doencas.desassociar(selecionada.id, med.id)
      else await api.doencas.associar(selecionada.id, med.id)
      await abrir(selecionada.id)
    } catch (e) {
      tratar(e)
    }
  }

  return (
    <main className="min-h-full px-5 pb-16 pt-28">
      <div className="mx-auto max-w-6xl">
        <div className="rotulo text-accent-text">Gerenciar</div>
        <h1 className="mt-3 text-[40px] font-light">Doenças e medicamentos monitorados</h1>
        <p className="mt-2 max-w-xl text-muted">
          Associe a cada doença os medicamentos cujas vendas servem de sinal para o modelo.
        </p>
        {erro && <div className="mt-6"><Aviso tipo="erro">{erro}</Aviso></div>}

        <div className="mt-8 grid gap-4 lg:grid-cols-3">
          <Lista
            titulo="Doenças"
            itens={doencas}
            selecionado={selecionada?.id}
            onSelecionar={abrir}
            onCriar={async (nome) => { await api.doencas.criar(nome); await recarregar() }}
            onRenomear={async (id, nome) => { await api.doencas.renomear(id, nome); await recarregar(); if (selecionada?.id === id) await abrir(id) }}
            onRemover={async (id) => { await api.doencas.remover(id); if (selecionada?.id === id) setSelecionada(null); await recarregar() }}
            onErro={tratar}
          />
          <Lista
            titulo="Medicamentos"
            itens={medicamentos}
            onCriar={async (nome) => { await api.medicamentos.criar(nome); await recarregar() }}
            onRenomear={async (id, nome) => { await api.medicamentos.renomear(id, nome); await recarregar(); if (selecionada) await abrir(selecionada.id) }}
            onRemover={async (id) => { await api.medicamentos.remover(id); await recarregar(); if (selecionada) await abrir(selecionada.id) }}
            onErro={tratar}
          />
          <section className="painel p-5">
            <div className="rotulo text-muted">Associação</div>
            {!selecionada ? (
              <p className="mt-4 text-[14px] text-muted">Selecione uma doença para escolher seus medicamentos.</p>
            ) : (
              <>
                <h2 className="mt-2 text-[22px] font-light">{selecionada.nome}</h2>
                <div className="mt-4 space-y-1">
                  {medicamentos.length === 0 && <p className="text-[14px] text-muted">Cadastre medicamentos primeiro.</p>}
                  {medicamentos.map((m) => {
                    const assoc = selecionada.medicamentos.some((x) => x.id === m.id)
                    return (
                      <label key={m.id} className="flex cursor-pointer items-center gap-3 rounded-md px-2 py-2 hover:bg-white/5">
                        <input type="checkbox" className="h-4 w-4 accent-[#f07a45]" checked={assoc} onChange={() => alternar(m, assoc)} />
                        <span className="text-[14px]">{m.nome}</span>
                      </label>
                    )
                  })}
                </div>
              </>
            )}
          </section>
        </div>
      </div>
    </main>
  )
}

function Lista({
  titulo,
  itens,
  selecionado,
  onSelecionar,
  onCriar,
  onRenomear,
  onRemover,
  onErro,
}: {
  titulo: string
  itens: Item[]
  selecionado?: number
  onSelecionar?: (id: number) => void
  onCriar: (nome: string) => Promise<void>
  onRenomear: (id: number, nome: string) => Promise<void>
  onRemover: (id: number) => Promise<void>
  onErro: (e: unknown) => void
}) {
  const [novo, setNovo] = useState('')
  const [editando, setEditando] = useState<{ id: number; nome: string } | null>(null)

  const executar = async (f: () => Promise<void>) => {
    try {
      await f()
    } catch (e) {
      onErro(e)
    }
  }

  const criar = (e: FormEvent) => {
    e.preventDefault()
    executar(async () => {
      await onCriar(novo.trim())
      setNovo('')
    })
  }

  return (
    <section className="painel p-5">
      <div className="rotulo flex justify-between text-muted">
        {titulo} <span className="text-faint">{itens.length}</span>
      </div>
      <form onSubmit={criar} className="mt-4 flex gap-2">
        <input className="campo py-2" required value={novo} onChange={(e) => setNovo(e.target.value)} placeholder={`Adicionar ${titulo.toLowerCase().slice(0, -1)}`} />
        <button className="btn-accent">Adicionar</button>
      </form>
      <ul className="mt-3 divide-y divide-white/8">
        {itens.map((i) => (
          <li key={i.id} className={`group flex items-center gap-2 py-1.5 ${selecionado === i.id ? 'text-accent-text' : ''}`}>
            {editando?.id === i.id ? (
              <form
                className="flex flex-1 gap-2"
                onSubmit={(e) => {
                  e.preventDefault()
                  executar(async () => {
                    await onRenomear(i.id, editando.nome.trim())
                    setEditando(null)
                  })
                }}
              >
                <input autoFocus className="campo py-1.5" value={editando.nome} onChange={(e) => setEditando({ id: i.id, nome: e.target.value })} />
                <button className="btn-line py-1.5">Salvar</button>
                <button type="button" className="btn-ghost py-1.5" onClick={() => setEditando(null)}>×</button>
              </form>
            ) : (
              <>
                <button className="flex-1 truncate rounded px-1 py-1 text-left text-[14px] hover:text-ink disabled:cursor-default" disabled={!onSelecionar} onClick={() => onSelecionar?.(i.id)}>
                  {i.nome}
                </button>
                <button className="btn-ghost px-2 py-1 text-[12px] text-muted opacity-0 group-hover:opacity-100 focus:opacity-100" onClick={() => setEditando({ id: i.id, nome: i.nome })}>
                  Editar
                </button>
                <button
                  className="btn-ghost px-2 py-1 text-[12px] text-alert opacity-0 group-hover:opacity-100 focus:opacity-100"
                  onClick={() => confirm(`Excluir "${i.nome}"?`) && executar(() => onRemover(i.id))}
                >
                  Excluir
                </button>
              </>
            )}
          </li>
        ))}
        {itens.length === 0 && <li className="py-3 text-[14px] text-faint">Nada cadastrado ainda.</li>}
      </ul>
    </section>
  )
}
