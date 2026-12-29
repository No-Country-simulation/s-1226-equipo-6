import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

export const DEFAULT_LOCALE = 'es-AR'

// Cada JSON en locales/es-AR/ es un namespace (uno por módulo)
const files = import.meta.glob<Record<string, unknown>>('./locales/es-AR/*.json', {
  eager: true,
  import: 'default',
})

const esAR = Object.fromEntries(
  Object.entries(files).map(([path, content]) => [
    path.split('/').pop()!.replace('.json', ''),
    content,
  ]),
)

i18n.use(initReactI18next).init({
  resources: { [DEFAULT_LOCALE]: esAR },
  lng: DEFAULT_LOCALE,
  fallbackLng: DEFAULT_LOCALE,
  defaultNS: 'common',
  interpolation: { escapeValue: false },
})

export default i18n
