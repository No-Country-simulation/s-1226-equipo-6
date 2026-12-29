import { createBrowserRouter } from 'react-router-dom'
import { HealthPage } from './HealthPage'

export const router = createBrowserRouter([{ path: '/', element: <HealthPage /> }])
