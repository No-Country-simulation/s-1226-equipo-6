# Guía: cliente API del Frontend

Esta guía explica cómo generar y utilizar el cliente API de EdiFlow a partir del contrato OpenAPI del backend.

## 1. Tecnología utilizada

Utilizamos **Orval** para generar automáticamente:

- Tipos de TypeScript.
- Funciones para consumir los endpoints.
- Hooks compatibles con TanStack Query.

La configuración se encuentra en `frontend/orval.config.ts`.

## 2. Requisitos previos

Antes de generar el cliente API:

1. Tener instaladas las dependencias del frontend.
2. Tener el backend funcionando en `http://localhost:8000`.
3. Comprobar que el contrato OpenAPI está disponible en:

   `http://localhost:8000/openapi.json`

## 3. Generar el cliente API

Desde la carpeta `frontend`, ejecutar:

```bash
npm run gen:api
```

Orval leerá el contrato OpenAPI y generará los archivos dentro de:

```text
src/api/generated/
```

No modificar manualmente los archivos generados. Los cambios deben realizarse en el backend o en la configuración de Orval.

## 4. Utilizar los hooks generados

Los hooks generados pueden utilizarse directamente en los componentes de React.

Ejemplo:

```tsx
import { useHealthV1ApiV1HealthGet } from '../api/generated/system'

export function HealthPage() {
  const { isPending, isError } = useHealthV1ApiV1HealthGet()

  if (isPending) return <p>Consultando...</p>
  if (isError) return <p>Error de conexión</p>

  return <p>Servidor disponible</p>
}
```

## 5. Cliente HTTP

El archivo `src/api/http.ts` centraliza las solicitudes HTTP.

Incluye:

- Envío de cookies mediante `credentials: 'include'`.
- Cabecera `X-Requested-With: ediflow`.
- Manejo de respuestas HTTP exitosas y errores.
- Clase `ApiError` para conservar el estado y código del error.
- Acceso a mensajes traducidos según el código del error.

## 6. Cuándo regenerar

Ejecutar nuevamente `npm run gen:api` cuando:

- Se agreguen endpoints al backend.
- Se modifiquen los esquemas de entrada o salida.
- Se actualicen los contratos de autenticación.
- Se modifiquen los identificadores de operaciones.

Es necesario que el backend esté actualizado y funcionando para obtener el contrato más reciente.

## 7. Importante

Los endpoints y tipos generados dependen del contrato OpenAPI disponible en el backend.

Cuando se incorporen los endpoints de autenticación, se debe regenerar el cliente para obtener sus respectivos tipos y hooks.

## 8. Integración pendiente: autenticación

La integración de autenticación depende de la tarjeta BE-04, que actualmente se encuentra en progreso.

Cuando el backend publique los endpoints y esquemas definitivos de autenticación, se deberá:

- Regenerar el cliente API con `npm run gen:api`.
- Implementar el hook `useAuthMe()` o su equivalente.
- Integrar el manejo global de respuestas 401 y la redirección a la ruta de login definida por el proyecto.

No se deben asumir endpoints ni rutas de autenticación antes de que estén definidos en el contrato del backend.