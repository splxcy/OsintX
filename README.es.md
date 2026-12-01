# OsintX 3.0 — vista previa de desarrollo

Espacio de trabajo orientado a la privacidad para organizar revisiones propias o explícitamente autorizadas.

[English](README.md)

## Fase 1

Esta es la primera fase de desarrollo de 3.0 (`3.0.0-dev.1`), no un reemplazo terminado de 2.2.

- Interfaz HUD adaptable, con navegación, tarjetas y mensajes de estado accesibles.
- Clasificación local de formatos: dominios, IPv4/IPv6, URL, correo, alias y URL de repositorios GitHub. No verifica identidades ni consulta Internet.
- Seis categorías de revisión manual para activos autorizados y la seguridad de cuentas propias.
- Historial SQLite con límite de 100 registros, eliminación y exportación JSON y Markdown.
- Solo se conserva la categoría, el estado y la fecha. La entrada del clasificador se procesa en el navegador y se borra al enviar.
- Servicio exclusivamente local, control de origen en operaciones de escritura, cabeceras de seguridad y respuestas de API sin caché.

Se mantiene el código de los conectores originales y las bases de datos anteriores. Las rutas heredadas **no se publican** en esta fase: el historial anterior no tiene aislamiento de acceso, ciertos conectores devuelven información personal innecesaria y la ruta de brechas puede devolver credenciales. No se ejecutan búsquedas automáticas, consultas a IA externa ni accesos a la caché anterior. El historial nuevo usa `backend/osintx_v3.db`, sin leer ni migrar `osintx.db`.

## Instalación en Windows (PowerShell)

Requisitos: Python 3.12 o posterior y Git. Ejecuta los siguientes comandos en PowerShell:

```powershell
git clone https://github.com/splxcy/OsintX.git
cd OsintX
git switch feature/osintx-v3
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Si tienes una versión posterior de Python, úsala en el comando `py`. Abre `http://127.0.0.1:8000/` en el navegador. No se necesitan claves de API ni configuración `.env` para esta vista previa. Detén el servidor con Ctrl+C. No lo expongas en una dirección pública ni mediante un proxy: esta fase es de un único usuario y está diseñada para el equipo local.

Si ya estás revisando la rama antes de fusionarla, utiliza tu copia local sin volver a clonar.

## Pruebas

Desde la raíz del repositorio, después de instalar las dependencias:

```powershell
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las pruebas utilizan una base SQLite temporal. No consultan cuentas reales, servicios externos ni el historial existente.

Pruebas opcionales del clasificador JavaScript (Node.js 20+): `node --test tests/test_classifier.cjs` desde `backend`.

## Arquitectura

| Componente | Responsabilidad |
|---|---|
| `backend/main.py` | FastAPI, ciclo de vida, acceso local e interfaz estática |
| `backend/review_store.py` | Modelo SQLAlchemy para metadatos de revisión |
| `backend/routers/reviews.py` | Historial validado, limitado y exportación |
| `backend/static/` | HTML, CSS y JavaScript adaptable |
| `backend/tests/` | Pruebas locales de API y privacidad |
| `backend/routers/`, `backend/services/` | Conectores originales de 2.2, conservados pero inactivos |

La interfaz utiliza Space Grotesk y JetBrains Mono si están instaladas localmente, con alternativas del sistema para no descargar fuentes externas.

## API local

| Método | Ruta | Propósito |
|---|---|---|
| GET | `/api/status` | Versión y estado local |
| GET | `/api/reviews` | Listar metadatos de revisiones |
| POST | `/api/reviews` | Registrar categoría y estado |
| DELETE | `/api/reviews/{id}` | Eliminar un registro |
| GET | `/api/reviews/export?fmt=json` | Exportar historial JSON (`md` también disponible) |

Solo se aceptan categorías y estados predefinidos; se rechazan campos arbitrarios.

## Uso responsable y próximas fases

Utiliza OsintX únicamente en activos y cuentas propias o con permiso explícito. No recopiles contraseñas filtradas ni datos sensibles de otras personas, y evita incluir secretos en los informes.

Antes de reconsiderar integraciones externas, las próximas fases deben priorizar la autorización, el alcance explícito de la revisión, la retención mínima de información y las pruebas de privacidad y accesibilidad. Consulta las [notas de revisión de la fase 1](docs/phase-1.md).
