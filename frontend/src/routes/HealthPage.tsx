import { useTranslation } from 'react-i18next'
import { useHealthV1ApiV1HealthGet } from '../api/generated/system'

export function HealthPage() {
  const { t } = useTranslation()
  const { isPending, isError } = useHealthV1ApiV1HealthGet()

  const status = isPending ? 'loading' : isError ? 'error' : 'ok'

  return (
    <main className="p-8">
      <h1 className="text-2xl font-bold">{t('health.title')}</h1>
      <p>{t(`health.${status}`)}</p>
    </main>
  )
}
