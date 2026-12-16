# Inicio de sesión

Antes de comenzar cualquier tarea, el agente debe leer estos archivos en orden:

1. [`CONTEXT.es.md`](../CONTEXT.es.md) — contexto activo de la empresa, negocio, usuarios y reglas de dominio.
2. [`README.md`](../README.md) — propósito del monorepo y distribución de responsabilidades.
3. [`memory-bank/proyectbrief.md`](../memory-bank/proyectbrief.md) — objetivo del proyecto y áreas de negocio prioritarias.
4. [`memory-bank/techContext.md`](../memory-bank/techContext.md) — stack, arquitectura y restricciones técnicas vigentes.
5. [`memory-bank/progress.md`](../memory-bank/progress.md) — estado actual, hitos completados y trabajo pendiente.

Después de estas lecturas:

- Leer [`README.md`](./README.md) de la carpeta que se va a modificar.
- Leer el `README.md` de la subcarpeta concreta antes de tocar código.
- Si la tarea corresponde a otra carpeta del monorepo, sustituir `packages/README.md` por el `README.md` de esa carpeta.
- Usar [`CONTEXT.md`](../CONTEXT.md) solo como referencia en inglés cuando esté actualizado; `CONTEXT.es.md` es la versión activa utilizada por este proyecto.

No modificar archivos hasta haber confirmado qué responsabilidad posee la carpeta y qué restricciones aplican a la tarea.

## Flujo obligatorio antes de cada commit

Antes de crear cualquier commit, ejecutar estos pasos exactamente en este orden:

1. **Validar el alcance:** revisar `git status` y confirmar que solo se incluyen los archivos necesarios para la tarea.
2. **Ejecutar comprobaciones:** lanzar los tests, linters o compilaciones específicos que correspondan a los archivos modificados y al comportamiento afectado.
3. **Revisar el diff:** ejecutar `git diff --check` y `git diff` para detectar errores, cambios accidentales y contenido sensible antes de hacer staging.
4. **Actualizar documentación:** verificar y actualizar el `README.md` o documentación relacionada cuando el cambio modifique comportamiento, configuración o uso.
5. **Preparar y confirmar:** ejecutar `git diff --stat`, agregar únicamente los archivos revisados con `git add` y confirmar el commit con un mensaje breve que describa el cambio realizado.

## Archivos protegidos sin autorización previa

El agente no debe modificar, eliminar, renombrar ni incluir en un commit los siguientes archivos o grupos sin autorización explícita del desarrollador:

1. Secretos y variables locales: `.env`, `.env.*`, `secrets/**`, archivos con claves, tokens o credenciales.
2. Contexto de empresa: [`CONTEXT.md`](../CONTEXT.md) y [`CONTEXT.es.md`](../CONTEXT.es.md), salvo que el desarrollador solicite expresamente actualizarlo.
3. Memoria del proyecto: `memory-bank/**`, incluidos los archivos de briefing, progreso y contexto técnico.
4. Archivos de bloqueo de dependencias: `pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `uv.lock` y `poetry.lock`.
5. Configuración sensible o de plataforma: `.git/**`, `.github/**`, configuración de despliegue, infraestructura de producción y credenciales de servicios.
6. Cambios ajenos: cualquier archivo que el desarrollador haya modificado antes o que no pertenezca al alcance solicitado.

Si una tarea requiere tocar una ruta protegida, el agente debe detener la modificación, explicar qué archivo necesita cambiar y pedir autorización antes de continuar.
