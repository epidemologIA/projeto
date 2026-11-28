import { useState, type FormEvent } from 'react'
import { SeletorLocal } from '../components/SeletorLocal'
import { Abas, Aviso, Campo, Linha, PaginaFormulario } from '../components/ui'
import { api, ApiError, mascaraCnpj, type Farmacia } from '../lib/api'

type Modo = 'cadastro' | 'consulta'

const VAZIA: Farmacia = { cnpj: '', nome: '', email: '', estado: '', cidade: '', macro_regiao: '' }

export default function Farmacias() {
  const [aba, setAba] = useState<Modo>('cadastro')
  return (
    <PaginaFormulario
      rotulo="Para farmácias"
      titulo={
        <>
          Antecipe a demanda <span className="text-accent-text">antes da fila</span> chegar ao balcão.
        </>
      }
      descricao={
        <>
          <p>
            Quando o sistema identificar sinais de surto na sua região, sua farmácia recebe por e-mail
            um relatório em PDF com o que levou ao alerta:
          </p>
          <ul className="mt-4 space-y-2 text-[14px]">
            {[
              'Previsão de casos para as próximas 4 semanas e nível de alerta',
              'Variação nas vendas de medicamentos controlados (ANVISA)',
              'Condições meteorológicas (NASA POWER)',
              'Comparação com o mesmo período de anos anteriores',
            ].map((t) => (
              <li key={t} className="flex gap-2.5">
                <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-accent" />
                {t}
              </li>
            ))}
          </ul>
          <p className="mt-4">Assim dá para ajustar compras e estoque sem faltar nem sobrar.</p>
        </>
      }
    >
      <Abas<Modo>
        abas={[
          ['cadastro', 'Cadastrar farmácia'],
          ['consulta', 'Consultar cadastro'],
        ]}
        ativa={aba}
        onChange={setAba}
      />
      <div className="pt-6">{aba === 'cadastro' ? <Cadastro /> : <Consulta />}</div>
    </PaginaFormulario>
  )
}

function FormFarmacia({
  inicial,
  bloquearCnpj,
  rotuloEnviar,
  onEnviar,
}: {
  inicial: Farmacia
  bloquearCnpj?: boolean
  rotuloEnviar: string
  onEnviar: (f: Farmacia) => Promise<void>
}) {
  const [f, setF] = useState<Farmacia>({ ...inicial, cnpj: mascaraCnpj(inicial.cnpj) })
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    setEnviando(true)
    setErros({})
    setErro('')
    try {
      await onEnviar({ ...f, macro_regiao: f.macro_regiao || null })
    } catch (err) {
      if (err instanceof ApiError) {
        setErros(err.errors)
        setErro(err.status === 409 ? 'Já existe uma farmácia com esse CNPJ ou e-mail.' : err.message)
      } else setErro('Erro inesperado.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} className="space-y-5">
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <Campo rotulo="CNPJ" erro={erros.cnpj}>
        <input className="campo" required disabled={bloquearCnpj} inputMode="numeric" value={f.cnpj} aria-invalid={!!erros.cnpj} onChange={(e) => setF({ ...f, cnpj: mascaraCnpj(e.target.value) })} placeholder="00.000.000/0000-00" />
      </Campo>
      <Campo rotulo="Nome da farmácia" erro={erros.nome}>
        <input className="campo" required value={f.nome} aria-invalid={!!erros.nome} onChange={(e) => setF({ ...f, nome: e.target.value })} />
      </Campo>
      <Campo rotulo="E-mail para relatórios" erro={erros.email}>
        <input className="campo" type="email" required value={f.email} aria-invalid={!!erros.email} onChange={(e) => setF({ ...f, email: e.target.value })} placeholder="compras@suafarmacia.com.br" />
      </Campo>
      <SeletorLocal estado={f.estado} cidade={f.cidade} erros={erros} onChange={(l) => setF({ ...f, ...l })} />
      <Campo rotulo="Macrorregião de saúde (opcional)" erro={erros.macro_regiao}>
        <input className="campo" value={f.macro_regiao ?? ''} onChange={(e) => setF({ ...f, macro_regiao: e.target.value })} />
      </Campo>
      <button className="btn-accent w-full py-3 text-[14px]" disabled={enviando}>
        {enviando ? 'Enviando…' : rotuloEnviar}
      </button>
    </form>
  )
}

function Cadastro() {
  const [feita, setFeita] = useState<Farmacia | null>(null)
  if (feita)
    return (
      <div className="space-y-5">
        <Aviso tipo="ok">
          <b>{feita.nome}</b> cadastrada. Enviamos um <b>relatório de exemplo</b> para {feita.email}; os
          próximos relatórios de {feita.cidade}/{feita.estado} chegam no mesmo e-mail.
        </Aviso>
        <button className="btn-line w-full" onClick={() => setFeita(null)}>Cadastrar outra farmácia</button>
      </div>
    )
  return <FormFarmacia inicial={VAZIA} rotuloEnviar="Cadastrar farmácia" onEnviar={async (f) => setFeita(await api.farmacias.criar(f))} />
}

function Consulta() {
  const [cnpj, setCnpj] = useState('')
  const [farmacia, setFarmacia] = useState<Farmacia | null>(null)
  const [editando, setEditando] = useState(false)
  const [msg, setMsg] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null)
  const [enviando, setEnviando] = useState(false)

  const enviarRelatorio = async () => {
    if (!farmacia) return
    setEnviando(true)
    setMsg(null)
    try {
      const r = await api.farmacias.enviarRelatorio(farmacia.cnpj)
      setMsg({ tipo: 'ok', texto: `Relatório de exemplo enviado para ${r.enviado_para}.` })
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err instanceof ApiError ? err.message : 'Erro inesperado.' })
    } finally {
      setEnviando(false)
    }
  }

  const buscar = async (e: FormEvent) => {
    e.preventDefault()
    setMsg(null)
    setFarmacia(null)
    setEditando(false)
    try {
      setFarmacia(await api.farmacias.obter(cnpj))
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err instanceof ApiError ? err.message : 'Erro inesperado.' })
    }
  }

  const remover = async () => {
    if (!farmacia || !confirm(`Remover o cadastro de ${farmacia.nome}?`)) return
    try {
      await api.farmacias.remover(farmacia.cnpj)
      setFarmacia(null)
      setCnpj('')
      setMsg({ tipo: 'ok', texto: 'Cadastro removido.' })
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err instanceof ApiError ? err.message : 'Erro inesperado.' })
    }
  }

  return (
    <div className="space-y-5">
      <form onSubmit={buscar} className="flex items-end gap-2">
        <div className="flex-1">
          <Campo rotulo="CNPJ da farmácia">
            <input className="campo" required inputMode="numeric" value={cnpj} onChange={(e) => setCnpj(mascaraCnpj(e.target.value))} placeholder="00.000.000/0000-00" />
          </Campo>
        </div>
        <button className="btn-line py-2.5">Consultar</button>
      </form>
      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
      {farmacia && !editando && (
        <div>
          <Linha rotulo="Nome">{farmacia.nome}</Linha>
          <Linha rotulo="CNPJ">{mascaraCnpj(farmacia.cnpj)}</Linha>
          <Linha rotulo="E-mail">{farmacia.email}</Linha>
          <Linha rotulo="Local">{farmacia.cidade}/{farmacia.estado}</Linha>
          {farmacia.macro_regiao && <Linha rotulo="Macrorregião">{farmacia.macro_regiao}</Linha>}
          <div className="border-t border-white/10" />
          <button className="btn-accent mt-5 w-full" onClick={enviarRelatorio} disabled={enviando}>
            {enviando ? 'Gerando e enviando o PDF…' : 'Enviar relatório de exemplo por e-mail'}
          </button>
          <div className="mt-2 flex gap-2">
            <button className="btn-line flex-1" onClick={() => setEditando(true)}>Alterar dados</button>
            <button className="btn-danger flex-1" onClick={remover}>Remover cadastro</button>
          </div>
        </div>
      )}
      {farmacia && editando && (
        <FormFarmacia
          inicial={farmacia}
          bloquearCnpj
          rotuloEnviar="Salvar alterações"
          onEnviar={async ({ nome, email, estado, cidade, macro_regiao }) => {
            setFarmacia(await api.farmacias.atualizar(farmacia.cnpj, { nome, email, estado, cidade, macro_regiao }))
            setEditando(false)
            setMsg({ tipo: 'ok', texto: 'Dados atualizados.' })
          }}
        />
      )}
    </div>
  )
}
