import { Link } from 'react-router-dom'
import { MARCA } from '../config'

const ETAPAS = [
  ['01', 'Sinais', 'Vendas de medicamentos (ANVISA/SNGPC), buscas no Google Trends e clima (INMET), semana a semana.'],
  ['02', 'Modelo', 'Redes LSTM treinadas com o histórico de notificações do SINAN aprendem quais padrões antecedem surtos.'],
  ['03', 'Alerta', 'Regiões com sinais atípicos ficam em vermelho no mapa e disparam avisos por WhatsApp e relatórios para farmácias.'],
] as const

export default function Sobre() {
  return (
    <main className="min-h-full px-5 pb-20 pt-28">
      <div className="mx-auto max-w-5xl">
        <div className="rotulo text-accent-text">O problema</div>
        <h1 className="mt-4 max-w-4xl text-[40px] font-light leading-[1.1] sm:text-[56px]">
          O SUS descobre as epidemias de dengue <span className="text-accent-text">tarde</span>.
        </h1>
        <p className="mt-6 max-w-2xl text-[17px] leading-relaxed text-muted">
          A notificação leva semanas para se consolidar no SINAN. Quando a curva aparece no boletim, a
          transmissão já se espalhou e as ações de controle começam atrasadas. Somam-se a isso a
          subnotificação e a falta de medicamentos e repelentes nas farmácias durante os picos.
        </p>

        <div className="mt-16 grid gap-4 md:grid-cols-3">
          {ETAPAS.map(([n, t, d]) => (
            <div key={n} className="painel p-6">
              <div className="text-[40px] font-extralight text-accent-text">{n}</div>
              <div className="mt-2 text-[20px] font-medium">{t}</div>
              <p className="mt-2 text-[14px] leading-relaxed text-muted">{d}</p>
            </div>
          ))}
        </div>

        <div className="mt-16 grid gap-10 md:grid-cols-2">
          <section>
            <div className="rotulo text-accent-text">Por que funciona</div>
            <p className="mt-4 leading-relaxed text-muted">
              Estudos mostram que a venda de medicamentos sem receita acompanha — e às vezes antecede — os
              dados clínicos. Na França, as vendas previram a síndrome gripal com 1 a 3 semanas de
              antecedência. São indicadores <b className="text-ink">indiretos</b>: por isso o modelo é
              calibrado com as notificações oficiais.
            </p>
          </section>
          <section>
            <div className="rotulo text-accent-text">Fontes de dados</div>
            <ul className="mt-4 divide-y divide-white/10 border-y border-white/10 text-[14px]">
              {[
                ['Vendas em farmácias', 'ANVISA · SNGPC'],
                ['Clima', 'INMET · dados históricos'],
                ['Casos notificados', 'Ministério da Saúde · SINAN'],
                ['Buscas', 'Google Trends'],
                ['Malhas geográficas', 'IBGE'],
              ].map(([a, b]) => (
                <li key={a} className="flex justify-between py-2.5">
                  <span>{a}</span>
                  <span className="text-muted">{b}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <div className="mt-16 flex flex-wrap gap-3">
          <Link to="/mapa" className="btn-accent px-5 py-3 text-[14px]">Abrir o mapa</Link>
          <a href={MARCA.whatsapp} target="_blank" rel="noopener noreferrer" className="btn-line px-5 py-3 text-[14px]">
            Receber alertas
          </a>
        </div>
        <p className="rotulo mt-16 text-faint">{MARCA.nome} · {MARCA.slogan}</p>
      </div>
    </main>
  )
}
