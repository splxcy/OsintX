# OsintX 3.0 — revisión inicial

## Hallazgos en 2.2

| Área | Hallazgo | Tratamiento en la fase 1 |
|---|---|---|
| Brechas | La respuesta heredada incluía contraseñas y otros datos sensibles. | Conector no registrado; revisión manual de la propia cuenta. |
| Historial | Las rutas heredadas no separaban los datos por usuario. | Nuevo historial con metadatos mínimos, aislado del anterior. |
| Red | Los conectores heredados realizaban solicitudes externas sin límites de alcance suficientes. | Sin conectores externos en la vista previa. |
| Interfaz | Construcción dinámica de HTML con datos no confiables. | Creación de nodos y asignación de texto; política de contenido. |
| API | Inconsistencia entre métodos y rutas HTTP del cliente y servidor. | Nuevo contrato local acotado, probado con TestClient. |
| Autenticación | La configuración y el registro heredados requieren revisión antes de exponer el servicio. | Vista previa de usuario único y acceso exclusivamente local. |
| Caché | El almacenamiento heredado no tenía aislamiento suficiente. | Sin uso de la caché heredada; respuestas de API no almacenables. |

## Alcance de la fase 1

La base local sustituye temporalmente las rutas activas de 2.2. Los módulos existentes permanecen en el repositorio para revisión. No se modifica ni elimina `osintx.db`, ni se importan sus datos. El contrato nuevo almacena solo una categoría predefinida, un estado, fecha e identificador técnico. No se realizan consultas a Internet desde la aplicación.

La clasificación del navegador es una sugerencia sintáctica; no determina si un recurso existe, a quién pertenece ni si una revisión está autorizada. Los módulos son listas de revisión manual, no escáneres. Un indicador desconocido puede clasificarse manualmente sin almacenar su contenido.

## Siguientes decisiones técnicas

- Diseñar autorización explícita y verificable, sin asumir que los datos públicos permiten investigar a cualquier persona.
- Definir retención, eliminación y exportación de datos antes de crear otros tipos de registros.
- Mantener pruebas aisladas con datos ficticios y revisar accesibilidad y adaptación móvil.
- Evaluar conectores externos individualmente, minimizando datos enviados y recibidos, evitando recolectar credenciales o información personal sensible.
