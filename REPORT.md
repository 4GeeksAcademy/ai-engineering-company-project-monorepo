# Informe de mejoras - Brasaland

## Correcciones aplicadas

### Metadatos SEO

Se añadió el título y la descripción corporativa
en uis/website/app/layout.jsx.

Commit: 4b3c464.

### Refactorización del inventario

Se creó OrderOptions.tsx con dos componentes
reutilizables:

- IngredientOptions.
- LocationOptions.

Se integraron en los formularios de entradas
y salidas de inventario.

Commit: f59d765.

## Comparativa antes y después

| Aplicación | Métrica | Antes | Después |
|---|---|---:|---:|
| Website móvil | Performance | 84 | 95 |
| Website móvil | Accessibility | 94 | 100 |
| Website móvil | Best Practices | 96 | 96 |
| Website móvil | SEO | 40 | 60 |
| Website escritorio | Performance | 100 | 100 |
| Website escritorio | Accessibility | 94 | 100 |
| Website escritorio | Best Practices | 96 | 96 |
| Website escritorio | SEO | 40 | 60 |
| Backoffice escritorio | Performance | 98 | 97 |
| Backoffice escritorio | Accessibility | 100 | 100 |
| Backoffice escritorio | Best Practices | 96 | 96 |
| Backoffice escritorio | SEO | 60 | 60 |

## Valoración de resultados

El SEO del sitio corporativo mejoró 20 puntos
en móvil y escritorio.

La accesibilidad mejoró 6 puntos en ambos modos.
El rendimiento móvil aumentó 11 puntos, aunque
puede estar influido por la variabilidad de Lighthouse.

La refactorización reduce la duplicación del código
y facilita su mantenimiento.

## Validación

La compilación del backoffice terminó correctamente
después de la refactorización.

Las pruebas funcionales completas quedan pendientes.

## Limitaciones

El backend presentó problemas de conexión con Supabase,
lo que impidió resolver los errores 500 detectados.

No se obtuvo una mejora medible en las puntuaciones
del backoffice. Su rendimiento pasó de 98 a 97.

No se instalaron skills específicas de agente.
El análisis se realizó con asistencia de IA y
revisión del código.

## Conclusión

Se completó el ciclo de medición, análisis,
corrección y nueva medición.

Se consiguieron mejoras medibles en el sitio
corporativo y una refactorización del backoffice,
sin reestructurar la arquitectura.

Queda pendiente resolver la conexión del backend,
completar las pruebas funcionales y verificar
una mejora medible del backoffice.
