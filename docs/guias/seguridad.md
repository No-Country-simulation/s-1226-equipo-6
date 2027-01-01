# Seguridad: los mínimos de EdiFlow (SEC-01)

Cuatro cosas que cualquier revisión de código mira primero. Los valores salen de variables de entorno (`.env`), así cada instancia los ajusta sin tocar código.

## 1. Límite de intentos de login

- **Regla principal:** con **5 intentos fallidos del mismo email desde la misma IP en 15 minutos**, el siguiente responde `429` con `code: "TOO_MANY_ATTEMPTS"` y el header `Retry-After` (segundos). Mientras dura el bloqueo, **ni la contraseña correcta entra**.
- Los fallos se guardan en la tabla `login_attempts`. Sobreviven a un reinicio de la API y funcionan con varios procesos. Un login correcto antes del bloqueo borra el contador de ese email + IP.
- **Freno general por IP:** más de 20 intentos por minuto desde una IP, con cualquier email, responde `429 TOO_MANY_REQUESTS`. Frena a quien prueba muchos emails. Es en memoria (`app/core/rate_limit.py`).
- Variables: `LOGIN_MAX_FAILED_ATTEMPTS=5`, `LOGIN_LOCKOUT_MINUTES=15`, `LOGIN_IP_RATE_LIMIT_PER_MINUTE=20`.
- **Detrás de un proxy** (hosting de la demo, D-12), uvicorn tiene que correr con `--proxy-headers`. Si no, todos los usuarios parecen venir de la IP del proxy y se bloquean entre ellos.
- Código: `app/auth/attempts.py`.

## 2. CORS

- `CORS_ORIGINS` lista los orígenes que pueden llamar a la API desde el navegador, separados por coma. En desarrollo: `http://localhost:5173`. En la demo, front y API comparten dominio (D-12), así que **puede quedar vacía**: sin orígenes no se agrega CORS y el navegador bloquea cualquier otro dominio.
- **Nunca `"*"`**: la API usa cookies. Si alguien pone `CORS_ORIGINS=*`, la API no arranca y muestra el motivo.
- Métodos permitidos: `GET`, `POST`, `PUT`, `PATCH`, `DELETE` y `OPTIONS`. Headers permitidos: `Content-Type` y `X-Requested-With`, el del anti-CSRF de BE-04.
- Probarlo a mano con la API levantada:
  ```bash
  curl -i -H "Origin: http://localhost:5173" http://localhost:8000/api/v1/auth/me   # trae access-control-allow-origin
  curl -i -H "Origin: https://otro.com" http://localhost:8000/api/v1/auth/me        # NO trae access-control-allow-origin
  ```
  El header que decide es `access-control-allow-origin`: si no viene, el navegador bloquea la respuesta. Usá `-i` y no `-I`: `-I` hace un `HEAD`, y la API responde 405 a eso.
- Código: `app/core/cors.py`.

## 3. Cookie de sesión

- La cookie `session` sale con `HttpOnly` (JavaScript no la puede leer), `SameSite=Lax`, `Path=/` y vence en 8 horas.
- `Secure` (solo viaja por HTTPS) se activa sola con `ENV=production`. En `development` y `test` va sin `Secure`, porque en local se usa `http://`. Para forzarla, usá `SESSION_COOKIE_SECURE=true` o `false`.
- Junto con el header `X-Requested-With: ediflow` en los POST/PUT/PATCH/DELETE (BE-04), esto cubre CSRF.
- Código: `app/auth/router.py` y `Settings.session_cookie_secure` en `app/core/config.py`.

## 4. Secretos fuera del repo

- `.env` está en `.gitignore` y **nunca se sube**. `.env.example` se sube, pero solo con valores de ejemplo: `SECRET_KEY=cambiar-por-un-valor-aleatorio` y la contraseña del seed, que es solo de desarrollo. En producción, la API no arranca si `SECRET_KEY` es la de ejemplo o tiene menos de 32 caracteres.
- **El CI falla si alguien sube un secreto:** el job `secrets` de `.github/workflows/ci.yml` corre [gitleaks](https://github.com/gitleaks/gitleaks) sobre **todo el historial**. No usamos la acción `gitleaks/gitleaks-action` porque en repos de una organización pide una licencia. Corremos el binario oficial, con la versión fija y el checksum verificado.
- Revisar antes de hacer push (opcional): `gitleaks git --redact -v .`
- **Falso positivo** (algo que parece una clave y no lo es): agregá `# gitleaks:allow` al final de la línea. Si ya está en el historial, sumá su `Fingerprint` a `.gitleaksignore`. Las excepciones por carpeta van en `.gitleaks.toml`, como el cliente generado por Orval.
- **Si se sube un secreto real:** borrarlo del código no alcanza, porque queda en el historial. Hay que **rotarlo**: generar uno nuevo, cambiarlo donde se use y avisar al equipo.