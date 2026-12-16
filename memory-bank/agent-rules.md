# Reglas de agentes — ubicación del código

## Alcance

Esta regla aplica a todo el desarrollo futuro realizado por agentes en el monorepo Nexova. Es una fuente de ubicación dentro del Memory Bank y no reemplaza los README de cada carpeta.

## Regla principal

Antes de crear código de producto, el agente debe leer el README de la carpeta padre y el README de la plantilla o subcarpeta correspondiente. La estructura existente es la fuente de verdad para el punto de entrada y el destino de cada artefacto.

## Ubicaciones oficiales

| Tipo de producto              | Ubicación obligatoria                                              | Plantilla o README que debe seguirse                   |
| ----------------------------- | ------------------------------------------------------------------ | ------------------------------------------------------ |
| Sitio público                 | `uis/website/`                                                     | `uis/README.md` y el README de la subcarpeta si existe |
| Backoffice interno            | `uis/backoffice/`                                                  | `uis/README.md` y el README de la subcarpeta si existe |
| API central FastAPI           | `services/` y la ruta indicada por el README específico            | `services/README.md`                                   |
| Workers separados             | Subcarpeta propia bajo `services/`, solo cuando estén justificadas | `services/README.md`                                   |
| Agentes de IA                 | Subcarpeta propia bajo `agents/`                                   | `agents/_template/` y `agents/README.md`               |
| Skills reutilizables          | `skills/<nombre>/SKILL.md`                                         | `skills/README.md`                                     |
| Servidores MCP                | Subcarpeta propia bajo `mcps/`                                     | `mcps/README.md`                                       |
| Datos y pipelines             | `data/raw/`, `data/pipelines/`, `data/process/` o `data/eval/`     | README de `data/` y de la subcarpeta                   |
| Workflows                     | `workflows/`                                                       | `workflows/README.md`                                  |
| Infraestructura               | `infra/`                                                           | `infra/README.md`                                      |
| Recursos compartidos          | `shared/`                                                          | `shared/README.md`                                     |
| Tipos y librerías compartidas | `packages/`                                                        | `packages/README.md`                                   |

## Uso de plantillas

- Si existe una plantilla en la ruta de destino, el agente debe reutilizarla, adaptarla o ampliar su estructura.
- No debe crear un segundo árbol de frontend, API, agente o skill en otra carpeta del repositorio.
- Si la subcarpeta ya contiene código, configuración o pruebas, el agente debe continuar dentro de esa estructura y no iniciar una estructura paralela.
- No debe mover código existente a otra ubicación solo por conveniencia.

## Antes de crear una carpeta nueva

1. Confirmar que la ruta no está definida todavía por un README o por una plantilla existente.
2. Leer `README.md` de la carpeta padre.
3. Verificar si existe una subcarpeta, plantilla o paquete relacionado.
4. Crear la carpeta únicamente dentro de la responsabilidad prevista.
5. Documentar el punto de entrada y cómo ejecutar o probar el nuevo componente.

## Criterios de cumplimiento

La tarea se considera incorrecta si:

- Crea frontend fuera de `uis/`.
- Crea una API independiente fuera de `services/` sin justificar microservicios.
- Crea agentes fuera de `agents/` o duplica `agents/_template/` en otro lugar.
- Ignora una plantilla o README existente.
- Mantiene dos árboles paralelos para el mismo tipo de producto.
