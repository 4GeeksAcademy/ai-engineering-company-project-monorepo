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
| Backoffice escritorio | Performance | 98 | 98 |
| Backoffice escritorio | Accessibility | 100 | 100 |
| Backoffice escritorio | Best Practices | 96 | 100 |
| Backoffice escritorio | SEO | 60 | 60 |

## Valoración de resultados

- SEO del website: mejora de 40 a 60.
- Accesibilidad del website: mejora de 94 a 100.
- Rendimiento móvil: mejora observada de 84 a 95.
- Best Practices del backoffice: mejora de 96 a 100.

## Correcciones adicionales

Se recuperó la conexión con Supabase utilizando
Session Pooler en el puerto 5432.

Se verificaron los endpoints de incidencias y
resumen, ambos con respuesta HTTP 200.

Se añadió un icono SVG al backoffice.

## Validación

- Compilación correcta del backoffice.
- 75 de 75 pruebas automatizadas superadas.
- Cero pruebas automatizadas fallidas.
- Evidencia: audit/after/backoffice-tests.txt.

## Limitaciones

La indexación del backoffice permanece bloqueada.
Las pruebas manuales completas están pendientes.
La variabilidad de Lighthouse puede influir en
las puntuaciones de rendimiento.

## Conclusión

Se consiguieron mejoras medibles en ambos frontends
y se redujo la duplicación del código mediante dos
componentes reutilizables.
