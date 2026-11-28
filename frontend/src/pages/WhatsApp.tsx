import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { SeletorLocal } from '../components/SeletorLocal'
import { Abas, Aviso, Campo, Linha, PaginaFormulario } from '../components/ui'
import { api, ApiError, formatarTelefone, mascaraTelefone, type Usuario } from '../lib/api'

type Modo = 'cadastro' | 'consulta'

const VAZIO: Usuario = { numero: '', nome: '', estado: '', cidade: '', macro_regiao: '' }

export default function WhatsApp() {
  const { modo = 'cadastro' } = useParams()
  const [aba, setAba] = useState<Modo>(modo === 'consulta' ? 'consulta' : 'cadastro')
  const [chaveAba, setChaveAba] = useState(modo)
  if (chaveAba !== modo) {
    setChaveAba(modo)
    setAba(modo === 'consulta' ? 'consulta' : 'cadastro')
  }

  return (
    <PaginaFormulario
      rotulo="Alertas por WhatsApp"
      titulo={
        <>
          Saiba antes quando <span className="text-accent-text">a dengue</span> chegar no seu bairro.
        </>
      }
      descricao={
        <>
          <p>
            Cadastre seu número e a cidade onde você mora ou trabalha. Quando os sinais indicarem um
            possível aumento de casos, você recebe uma mensagem com orientações de prevenção.
          </p>
          <p className="mt-4">
            Pelo WhatsApp você também pode consultar a situação da sua cidade por texto ou áudio.
          </p>
        </>
      }
    >
      <Abas<Modo>
        abas={[
          ['cadastro', 'Cadastrar'],
          ['consulta', 'Consultar cadastro'],
        ]}
        ativa={aba}
        onChange={setAba}
      />
      <div className="pt-6">{aba === 'cadastro' ? <Cadastro /> : <Consulta />}</div>
    </PaginaFormulario>
  )
}

function FormUsuario({
  inicial,
  bloquearNumero,
  rotuloEnviar,
  onEnviar,
}: {
  inicial: Usuario
  bloquearNumero?: boolean
  rotuloEnviar: string
  onEnviar: (u: Usuario) => Promise<void>
}) {
  const [u, setU] = useState<Usuario>({ ...inicial, numero: mascaraTelefone(inicial.numero.replace(/^55/, '')) })
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    setEnviando(true)
    setErros({})
    setErro('')
    try {
      await onEnviar({ ...u, macro_regiao: u.macro_regiao || null })
    } catch (err) {
      if (err instanceof ApiError) {
        setErros(err.errors)
        setErro(err.message)
      } else setErro('Erro inesperado.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} className="space-y-5">
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <Campo rotulo="Nome" erro={erros.nome}>
        <input className="campo" required value={u.nome} aria-invalid={!!erros.nome} onChange={(e) => setU({ ...u, nome: e.target.value })} placeholder="Como podemos te chamar?" />
      </Campo>
      <Campo rotulo="Número de WhatsApp" erro={erros.numero} dica="Com DDD. Ex.: (83) 99999-0000">
        <input
          className="campo"
          required
          inputMode="tel"
          disabled={bloquearNumero}
          value={u.numero}
          aria-invalid={!!erros.numero}
          onChange={(e) => setU({ ...u, numero: mascaraTelefone(e.target.value) })}
          placeholder="(00) 00000-0000"
        />
      </Campo>
      <SeletorLocal estado={u.estado} cidade={u.cidade} erros={erros} onChange={(l) => setU({ ...u, ...l })} />
      <Campo rotulo="Macrorregião de saúde (opcional)" erro={erros.macro_regiao}>
        <input className="campo" value={u.macro_regiao ?? ''} onChange={(e) => setU({ ...u, macro_regiao: e.target.value })} placeholder="Ex.: 1ª Macrorregião" />
      </Campo>
      <button className="btn-accent w-full py-3 text-[14px]" disabled={enviando}>
        {enviando ? 'Enviando…' : rotuloEnviar}
      </button>
    </form>
  )
}

function Cadastro() {
  const [feito, setFeito] = useState<Usuario | null>(null)

  if (feito)
    return (
      <div className="space-y-5">
        <Aviso tipo="ok">
          Pronto, {feito.nome.split(' ')[0]}! Você vai receber alertas de <b>{feito.cidade}/{feito.estado}</b> no número{' '}
          {formatarTelefone(feito.numero)}.
        </Aviso>
        <div className="flex gap-2">
          <Link to="/mapa" className="btn-line flex-1">Ver o mapa</Link>
          <button className="btn-ghost flex-1" onClick={() => setFeito(null)}>Cadastrar outro número</button>
        </div>
      </div>
    )

  return (
    <FormUsuario
      inicial={VAZIO}
      rotuloEnviar="Quero receber alertas"
      onEnviar={async (u) => setFeito(await api.usuarios.criar(u))}
    />
  )
}

function Consulta() {
  const [numero, setNumero] = useState('')
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [editando, setEditando] = useState(false)
  const [msg, setMsg] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null)
  const [carregando, setCarregando] = useState(false)

  const buscar = async (e: FormEvent) => {
    e.preventDefault()
    setCarregando(true)
    setMsg(null)
    setUsuario(null)
    setEditando(false)
    try {
      setUsuario(await api.usuarios.obter(numero))
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err instanceof ApiError ? err.message : 'Erro inesperado.' })
    } finally {
      setCarregando(false)
    }
  }

  const cancelar = async () => {
    if (!usuario || !confirm('Cancelar o recebimento de alertas para este número?')) return
    try {
      await api.usuarios.remover(usuario.numero)
      setUsuario(null)
      setNumero('')
      setMsg({ tipo: 'ok', texto: 'Cadastro removido. Você não receberá mais alertas.' })
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err instanceof ApiError ? err.message : 'Erro inesperado.' })
    }
  }

  return (
    <div className="space-y-5">
      <form onSubmit={buscar} className="flex items-end gap-2">
        <div className="flex-1">
          <Campo rotulo="Seu número de WhatsApp">
            <input className="campo" required inputMode="tel" value={numero} onChange={(e) => setNumero(mascaraTelefone(e.target.value))} placeholder="(00) 00000-0000" />
          </Campo>
        </div>
        <button className="btn-line py-2.5" disabled={carregando}>
          {carregando ? 'Buscando…' : 'Consultar'}
        </button>
      </form>

      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}

      {usuario && !editando && (
        <div>
          <Linha rotulo="Nome">{usuario.nome}</Linha>
          <Linha rotulo="WhatsApp">{formatarTelefone(usuario.numero)}</Linha>
          <Linha rotulo="Local">{usuario.cidade}/{usuario.estado}</Linha>
          {usuario.macro_regiao && <Linha rotulo="Macrorregião">{usuario.macro_regiao}</Linha>}
          <div className="border-t border-white/10" />
          <div className="mt-5 flex gap-2">
            <button className="btn-line flex-1" onClick={() => setEditando(true)}>Alterar dados</button>
            <button className="btn-danger flex-1" onClick={cancelar}>Cancelar alertas</button>
          </div>
        </div>
      )}

      {usuario && editando && (
        <FormUsuario
          inicial={usuario}
          bloquearNumero
          rotuloEnviar="Salvar alterações"
          onEnviar={async ({ nome, estado, cidade, macro_regiao }) => {
            setUsuario(await api.usuarios.atualizar(usuario.numero, { nome, estado, cidade, macro_regiao }))
            setEditando(false)
            setMsg({ tipo: 'ok', texto: 'Dados atualizados.' })
          }}
        />
      )}
    </div>
  )
}
