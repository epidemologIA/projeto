/**
 * Cores do site para uso em JS (Leaflet/canvas e SVG não leem variáveis CSS).
 * Os mesmos valores estão como tokens do Tailwind em src/index.css — mantenha os dois iguais.
 * As cores dos níveis de risco ficam em src/lib/risco.ts (NIVEIS).
 */
export const COR = {
  destaque: '#1E76E1', // azul do "IA" da logo
  destaqueHover: '#2490FC', // azul do brilho/pontos da logo
  fundo: '#090C0A',
  texto: '#EFEDE6',
  textoSuave: '#9A9D96',
  textoFraco: '#5D625C',
  branco: '#FFFFFF',
} as const

/** Cor com transparência a partir de um hex (#RRGGBB). */
export function alfa(hex: string, a: number) {
  const n = parseInt(hex.slice(1), 16)
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`
}
