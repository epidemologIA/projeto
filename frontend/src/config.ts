/** Nome e textos da marca — troque aqui para renomear o projeto. */
export const MARCA = {
  nome: 'epidemIA',
  slogan: 'Vigilância antecipada de arboviroses',
  /** Conversa com o chatbot no WhatsApp */
  whatsapp: 'https://wa.me/5512991123125',
}

export type Doenca = 'dengue' | 'chikungunya' | 'zika'

export const DOENCAS: Record<
  Doenca,
  { nome: string; vetor: string; sintomas: string; medicamentos: string; matiz: string }
> = {
  dengue: {
    nome: 'Dengue',
    vetor: 'Aedes aegypti',
    sintomas: 'Febre alta, dor no corpo e atrás dos olhos',
    medicamentos: 'Paracetamol, dipirona, soro de reidratação',
    matiz: '#7a2f1d',
  },
  chikungunya: {
    nome: 'Chikungunya',
    vetor: 'Aedes aegypti e albopictus',
    sintomas: 'Febre e dor intensa nas articulações',
    medicamentos: 'Paracetamol, dipirona, compressas',
    matiz: '#4b3a17',
  },
  zika: {
    nome: 'Zika',
    vetor: 'Aedes aegypti',
    sintomas: 'Manchas vermelhas, coceira e conjuntivite',
    medicamentos: 'Paracetamol, antialérgicos, colírios',
    matiz: '#1e3b33',
  },
}

export const UFS = [
  ['AC', 'Acre'], ['AL', 'Alagoas'], ['AP', 'Amapá'], ['AM', 'Amazonas'], ['BA', 'Bahia'],
  ['CE', 'Ceará'], ['DF', 'Distrito Federal'], ['ES', 'Espírito Santo'], ['GO', 'Goiás'],
  ['MA', 'Maranhão'], ['MT', 'Mato Grosso'], ['MS', 'Mato Grosso do Sul'], ['MG', 'Minas Gerais'],
  ['PA', 'Pará'], ['PB', 'Paraíba'], ['PR', 'Paraná'], ['PE', 'Pernambuco'], ['PI', 'Piauí'],
  ['RJ', 'Rio de Janeiro'], ['RN', 'Rio Grande do Norte'], ['RS', 'Rio Grande do Sul'],
  ['RO', 'Rondônia'], ['RR', 'Roraima'], ['SC', 'Santa Catarina'], ['SP', 'São Paulo'],
  ['SE', 'Sergipe'], ['TO', 'Tocantins'],
] as const
