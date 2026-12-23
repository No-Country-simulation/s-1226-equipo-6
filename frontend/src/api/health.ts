import { useQuery } from '@tanstack/react-query'

// Confirmar la ruta con backend (BE-01): docs/05-api.md usa el prefijo /api/v1
const HEALTH_URL = '/api/health'

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: async () => {
      const response = await fetch(HEALTH_URL)
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      return true
    },
    retry: 1,
  })
}
