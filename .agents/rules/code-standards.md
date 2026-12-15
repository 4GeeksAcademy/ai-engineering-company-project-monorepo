# Estándares técnicos de código

Estas reglas son obligatorias para todo código nuevo o modificado. Aplícalas según el lenguaje y framework ya adoptados por el módulo; no introduzcas tecnología por preferencia personal.

## Nomenclatura

- Usa nombres descriptivos en inglés para símbolos de código y conserva el idioma establecido para documentación y textos de interfaz.
- Python: `snake_case` para módulos, funciones y variables; `PascalCase` para clases; constantes en `UPPER_SNAKE_CASE`.
- TypeScript/JavaScript: `camelCase` para variables y funciones; `PascalCase` para tipos y componentes UI; constantes globales inmutables en `UPPER_SNAKE_CASE`.
- Usa nombres de archivo y convenciones de componentes que ya aplique el módulo. No renombres archivos existentes para imponer una convención nueva.
- Nombra rutas API y recursos por dominio de negocio; mantén consistencia con los endpoints existentes.

## Tipado y contratos

- Declara tipos explícitos en interfaces públicas, funciones de dominio, entradas/salidas de API y datos compartidos.
- En Python, añade type hints y define modelos de entrada/salida con la solución ya usada por el servicio.
- En TypeScript, conserva el modo estricto del proyecto y evita `any`; usa `unknown` y narrowing cuando el dato no esté validado.
- Valida datos en el límite de entrada. No dupliques contratos: reutiliza `packages/shared/types/` cuando sea aplicable y compatible con el módulo consumidor.
- Mantén los contratos independientes de detalles de presentación o persistencia.

## Errores deterministas

- Valida precondiciones y datos externos antes de ejecutar lógica de dominio.
- Devuelve errores explícitos, tipados y estables; en APIs, traduce errores de dominio a códigos HTTP adecuados en el límite del servicio.
- No captures excepciones para ignorarlas, no devuelvas éxito ante fallos y no uses valores centinela ambiguos.
- Registra contexto útil sin incluir credenciales, tokens, datos personales de candidatos o empleados ni contenido sensible.
- Mantén el resultado de una operación predecible para la misma entrada y estado; aísla y documenta cualquier dependencia de tiempo, aleatoriedad o servicios externos.

## Fronteras de arquitectura

- Coloca interfaces, componentes y estado de presentación en `uis/`; coloca endpoints, reglas de negocio, integración y persistencia en `services/`.
- La UI consume contratos de API explícitos. No conectes una UI directamente a bases de datos ni dupliques en ella reglas de negocio autoritativas.
- El servicio valida y autoriza cada operación; no confíes en validaciones hechas únicamente por el cliente.
- Mantén el backend centralizado en `services/` según la arquitectura de la plantilla. No crees microservicios ni nuevas carpetas raíz sin autorización explícita.
- No asumas un framework de UI: detecta el usado en el módulo y documenta cualquier decisión nueva en `docs/`.

## Seguridad y configuración

- No hardcodees contraseñas, tokens, claves API, URLs privadas ni otros secretos en código, tests, documentación o logs.
- Lee configuración sensible desde variables de entorno o el gestor de secretos aprobado. Comprueba su presencia al iniciar y falla con un mensaje seguro y accionable si falta.
- Nunca imprimas, serialices ni devuelvas el valor de una variable de entorno o secreto. No expongas configuración interna en respuestas API.
- No leas ni modifiques archivos `.env`. Documenta solo nombres y propósito de variables en `.env.example`, sin valores reales, y únicamente si corresponde a la tarea.
- Trata datos de candidatos, empleados y clientes como sensibles: minimiza su acceso y evita incluirlos en logs o fixtures innecesarios.

## Comprobación

- Sigue los README, configuración, patrones y comandos del módulo más cercano; no inventes un comando de lint o test si no está configurado.
- Añade o actualiza pruebas para el comportamiento nuevo, incluidos casos de error relevantes.
- Ejecuta los linters, type-checks y tests disponibles para el área modificada antes de dar el trabajo por terminado.
