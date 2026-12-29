import { DEFAULT_LOCALE } from '../i18n'

export function formatDateTime(
  isoUtc: string,
  timeZone: string,
  locale: string = DEFAULT_LOCALE,
) {
  return new Intl.DateTimeFormat(locale, {
    dateStyle: 'short',
    timeStyle: 'short',
    timeZone,
  }).format(new Date(isoUtc))
}
