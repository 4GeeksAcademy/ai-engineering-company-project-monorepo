---
name: create-feature-module
description: Estandariza el scaffolding e implementación de un nuevo módulo funcional dentro de uis/ o services/ respetando contratos y fronteras del monorepo.
---

# Skill: Crear un módulo funcional

## Propósito

Estandarizar la creación de una funcionalidad nueva, limitada a una capa del monorepo: un endpoint o módulo backend en `services/`, o una vista/componente de interfaz en `uis/`. Mantén los límites entre presentación y lógica de negocio, reutiliza las decisiones existentes y valida la integración antes de finalizar.

## Contrato de entrada (Inputs)

Solicita o confirma estos tres datos antes de cambiar archivos:

1. **Nombre de la funcionalidad:** nombre breve, específico y orientado al dominio.
2. **Dominio/capa destino:** exactamente `uis/` o `services/`; identifica también la aplicación o servicio existente al que pertenece, si aplica.
3. **Especificación funcional:** actor, problema que resuelve, comportamiento esperado, entradas, salidas y reglas de negocio conocidas.

Si la especificación no define un comportamiento que afecte al contrato o a la seguridad, pregunta antes de asumirlo. No amplíes el alcance a la otra capa sin autorización; si hace falta integración entre UI y API, define el contrato y señala el trabajo pendiente en la otra capa.

## Protocolo de ejecución

Sigue esta secuencia sin saltarte pasos:

### 1. Preparar y comprobar límites

- Lee `AGENTS.md`, `CONTEXT.md`, `memory-bank/projectbrief.md`, `memory-bank/techContext.md` y `memory-bank/progress.md` antes de planificar.
- Lee el README de la carpeta destino y de la aplicación o servicio más cercano. Examina su estructura, manifiestos locales, convenciones, tests y comandos disponibles.
- Confirma que el destino pertenece a `uis/` o `services/`. No crees directorios raíz ni cambies estructura global.
- Consulta `.agents/rules/code-standards.md` y cumple sus reglas.
- No modifiques rutas protegidas, manifiestos globales, secretos ni archivos de gobernanza sin autorización explícita. Si el trabajo requiere una de esas modificaciones, detente y solicita autorización.

### 2. Definir el módulo y sus contratos

- Convierte la especificación en alcance concreto: comportamiento incluido, exclusiones, entradas, salidas, errores y permisos relevantes.
- Identifica contratos existentes que deban reutilizarse; usa `packages/shared/types/` cuando sea aplicable y no introduzcas dependencias incompatibles.
- Para un módulo de `services/`, define el contrato HTTP o de tarea, validación de entrada, salida, errores deterministas y separación entre endpoint, lógica de dominio e integración/persistencia conforme al patrón existente.
- Para un módulo de `uis/`, define componentes, estados de carga/vacío/error/éxito y el contrato que consume. Mantén en la UI solo presentación y validación de experiencia; la API conserva las reglas de negocio autoritativas.
- Si el módulo requiere un contrato de la otra capa que todavía no existe, documenta la interfaz esperada y no simules una integración productiva.

### 3. Crear archivos en orden

1. Crea únicamente la carpeta y los archivos del módulo bajo el destino aprobado, siguiendo la estructura del proyecto vecino.
2. Añade o actualiza la documentación local requerida por el README del área: objetivo, comportamiento, contratos y cómo ejecutar o probar.
3. Implementa primero los tipos/modelos y validación de límites; reutiliza tipos compartidos existentes cuando corresponda.
4. Implementa la lógica del módulo sin cruzar fronteras: UI mediante API; backend con reglas y acceso a datos en `services/`.
5. Añade pruebas focalizadas para el caso esperado, entradas inválidas y errores relevantes, siguiendo las herramientas presentes.
6. Integra el módulo mediante los puntos de registro/importación existentes. No edites manifiestos globales ni agregues dependencias sin autorización explícita.

### 4. Validar e integrar

- Ejecuta los comandos de test, lint y type-check declarados por el módulo o su configuración local; si no existen, ejecuta la comprobación disponible más cercana y registra la limitación.
- Revisa que la UI no acceda a persistencia, que el servicio no dependa de presentación y que los tipos/errores coincidan entre consumidor y proveedor.
- Inspecciona los archivos modificados y confirma que no se alteraron rutas protegidas, secretos, dependencias globales ni áreas ajenas.
- Actualiza `memory-bank/progress.md` con lo completado y los siguientes pasos. Actualiza `memory-bank/techContext.md` solo si se tomó una decisión arquitectónica o se añadió una restricción tecnológica.
- Si una actualización requerida de memoria o cualquier otra ruta protegida no está autorizada, detente antes de modificarla y solicita autorización; informa el bloqueo en el resultado.

## Criterios de aceptación (Definition of Done)

Marca la ejecución como completada solo si todos los puntos aplicables son verificables:

- [ ] El nombre, destino y comportamiento implementado corresponden a los Inputs confirmados.
- [ ] Los archivos están dentro de la aplicación o servicio correcto; no se alteró la estructura raíz ni se cruzaron las fronteras `uis/`–`services/`.
- [ ] Los contratos de entrada/salida y errores están tipados, validados y documentados; no se duplicaron tipos compartidos aplicables.
- [ ] Se añadieron pruebas del comportamiento nuevo y de los fallos relevantes.
- [ ] Los tests, linters y type-checks disponibles para el módulo terminan sin errores. Si alguna herramienta no existe, se identifica expresamente y no se afirma que pasó.
- [ ] No se modificaron secretos, archivos `.env`, manifiestos globales ni rutas protegidas sin autorización.
- [ ] `memory-bank/progress.md` refleja lo completado y los siguientes pasos; `techContext.md` se actualizó si hubo una decisión arquitectónica.
- [ ] La documentación local permite entender el propósito, el contrato y cómo ejecutar o validar el módulo.

Al finalizar, informa brevemente archivos creados/modificados, validaciones ejecutadas y cualquier limitación o siguiente paso pendiente. No hagas un commit salvo que el usuario lo solicite.
