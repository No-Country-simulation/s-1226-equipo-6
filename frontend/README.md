# Frontend EdiFlow

Requisitos: Node 22+ y el backend en http://localhost:8000.

```bash
npm install
npm run dev     # levanta el front; /api va al backend por proxy
npm run lint
npm run build
npm run format
```

- Textos: `src/i18n/locales/es-AR/<modulo>.json` (un namespace por módulo).
- Fechas: `formatDateTime(iso, building.timezone)` en `src/lib/dates.ts`.
- TypeScript fijado en 6.0: typescript-eslint todavía no admite la 7.
- Estilos con Tailwind. shadcn/ui está pendiente de confirmar (D-13).
