/**
 * Paleta da marca para uso em JS (Leaflet/canvas e SVG não leem variáveis CSS).
 * Os mesmos valores estão como tokens do Tailwind em src/index.css — mantenha os dois iguais.
 */
export const COR = {
  azulEscuro: '#1B0F47', // Azul escuro mantido — fundo
  azulVibrante: '#0B2A6B', // Azul vibrante escuro — painéis
  azul: '#1E6FD9', // Azul padrão — destaque, botões, linhas
  verdePastel: '#BFE3C8', // Verde pastel — detalhes, seleção
  azulClaro: '#DCE9F7', // Azul claro — textos secundários, fundos claros
  branco: '#FFFFFF',

  // papéis no tema escuro
  fundo: '#1B0F47',
  texto: '#FFFFFF',
  textoSuave: '#A9B9D6',
  textoFraco: '#6F7AA3',
} as const

/** Cor com transparência a partir de um hex (#RRGGBB). */
export function alfa(hex: string, a: number) {
  const n = parseInt(hex.slice(1), 16)
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`
}
