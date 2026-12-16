# AGENTS

## Inicio de sesión

Antes de comenzar cualquier tarea, el agente debe leer estos archivos en orden:

1. [`CONTEXT.es.md`](../CONTEXT.es.md) — contexto activo de la empresa, negocio, usuarios y reglas de dominio.
2. [`README.md`](../README.md) — propósito del monorepo y distribución de responsabilidades.
3. [`memory-bank/proyectbrief.md`](../memory-bank/proyectbrief.md) — objetivo del proyecto y áreas de negocio prioritarias.
4. [`memory-bank/techContext.md`](../memory-bank/techContext.md) — stack, arquitectura y restricciones técnicas vigentes.
5. [`memory-bank/progress.md`](../memory-bank/progress.md) — estado actual, hitos completados y trabajo pendiente.

Después de estas lecturas:

- Leer [`README.md`](./README.md) de la carpeta que se va a modificar.
- Leer el `README.md` de la subcarpeta concreta antes de tocar código.
- Si la tarea corresponde a otra carpeta del monorepo, sustituir `agents/README.md` por el `README.md` de esa carpeta.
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

## Regla de agentes de Nexova

### Alcance

Esta regla aplica a todos los archivos y subdirectorios creados dentro de `agents/`, incluidos los agentes derivados de `agents/_template/`. No modifica las reglas de `mcps/`, `skills/`, `services/` ni `workflows/`.

### Regla obligatoria

Cada agente nuevo debe declarar y respetar un contrato documental antes de implementar su lógica:

1. **Propósito y departamento:** identificar el proceso de Nexova que resuelve y el departamento responsable.
2. **Usuarios y límites:** describir quién puede usarlo, qué decisiones puede recomendar y qué acciones requieren aprobación humana.
3. **Fuentes de conocimiento:** indicar las fuentes consultadas y distinguir datos reales, datos sintéticos y información no autorizada.
4. **Herramientas autorizadas:** usar MCP o tools declaradas en `agents/`; no permitir llamadas directas a APIs externas desde el agente.
5. **Cumplimiento de dominio:** conservar requisitos aplicables de Nexova, especialmente el SLA de soporte de 24 horas, rankings de candidatos explicables y respuestas multilingües cuando corresponda.
6. **Evaluación mínima:** incluir casos de prueba para precisión, seguridad, transparencia, privacidad y comportamiento ante datos incompletos.

El contrato debe mantenerse en el `README.md` del agente y deberá actualizarse cuando cambien su propósito, permisos, fuentes o herramientas.

## Regla de desarrollo documentado

### Alcance

Esta regla aplica a todo el desarrollo realizado dentro de `agents/`, incluyendo agentes existentes, nuevos agentes derivados de `agents/_template/`, herramientas locales y pruebas asociadas.

### Requisitos obligatorios

Antes de implementar un agente o una modificación relevante:

1. **Registrar el propósito:** documentar qué problema de Nexova resuelve, qué departamento lo utiliza y qué resultado debe producir.
2. **Documentar la arquitectura:** indicar modelo o framework, fuentes de conocimiento, herramientas, MCP utilizados y flujo de datos.
3. **Definir permisos y límites:** declarar qué puede hacer automáticamente el agente y qué acciones requieren aprobación humana.
4. **Especificar configuración:** registrar variables necesarias, dependencias, datos sintéticos o reales y restricciones de entorno sin incluir secretos.
5. **Documentar pruebas:** describir cómo ejecutar las pruebas, los casos cubiertos y los criterios mínimos de aceptación.

### Mantenimiento

- Cada nuevo agente debe incluir un `README.md` propio dentro de su subcarpeta.
- Las modificaciones de comportamiento, herramientas, fuentes o contratos deben actualizar el `README.md` en la misma entrega.
- Los cambios en configuración o ejecución deben incluir instrucciones reproducibles.
- Los archivos de código no sustituyen la documentación: los comentarios explican detalles puntuales, mientras el README conserva la visión funcional y operativa.

La implementación se considera incompleta si el agente no tiene documentación suficiente para que otro desarrollador pueda entenderlo, ejecutarlo, probarlo y modificarlo sin consultar al autor original.
