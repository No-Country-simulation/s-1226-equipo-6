import { useTranslation } from 'react-i18next'
import { useHealth } from '../api/health'

export function HealthPage() {
  const { t } = useTranslation()
  const { isPending, isError } = useHealth()

  const status = isPending ? 'loading' : isError ? 'error' : 'ok'

  return (
    <main className="p-8">
      <h1 className="text-2xl font-bold">{t('health.title')}</h1>
      <p>{t(`health.${status}`)}</p>
    </main>
  )
}
