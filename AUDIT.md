# Auditoría de Rendimiento Frontend - Brasaland

## Objetivo

Analizar el rendimiento del sitio corporativo y del
backoffice, identificar problemas y aplicar mejoras
sin modificar la arquitectura existente.

## Entorno de medición

- Next.js 16.3.8.
- GitHub Codespaces.
- Lighthouse 13.5.0.
- Modo producción mediante npm run build y npm run start.
- Fecha: 30/11/2026.

## Resultados iniciales

| Aplicación | Performance | Accessibility | Best Practices | SEO |
|---|---:|---:|---:|---:|
| Website móvil | 84 | 94 | 96 | 40 |
| Website escritorio | 100 | 94 | 96 | 40 |
| Backoffice /incidents escritorio | 98 | 100 | 96 | 60 |

## Métricas iniciales del website móvil

- FCP: 1.0 s.
- LCP: 1.0 s.
- TBT: 630 ms.
- CLS: 0.
- Speed Index: 1.3 s.

## Problemas identificados

### SEO del sitio corporativo

El archivo app/layout.jsx no incluía metadatos de
título y descripción. Esta ausencia perjudicaba
las auditorías de SEO.

### Rendimiento JavaScript

Lighthouse detectó 50 KiB de JavaScript sin utilizar,
13 KiB de JavaScript antiguo y siete tareas largas.

El trabajo del hilo principal fue de 2.2 segundos,
incluyendo 912 ms de ejecución de scripts.

La causa exacta a nivel de módulos JavaScript
queda pendiente de confirmar.

### Backoffice

Se detectaron errores 404 en favicon.ico y errores
500 en /api/incidents y /api/incidents/summary.

Durante el diagnóstico, el backend no pudo iniciar
por un error de conexión con la base de datos
de Supabase.

La indexación está bloqueada. No se modificará
esta restricción únicamente para aumentar el SEO
de una herramienta interna de administración.

## Análisis de código duplicado

Se revisaron las páginas inbound/page.tsx y
outbound/page.tsx del módulo de inventario.

Caso 1: generación repetida de opciones de ingredientes.
Se propone extraer el componente IngredientOptions.

Caso 2: generación repetida de opciones de los 14 locales.
Se propone extraer el componente LocationOptions.

Ambos componentes permiten centralizar la lógica
sin modificar el comportamiento de los formularios.

## Resolución de incidencias detectadas

Se recuperó la conexión con Supabase mediante
Session Pooler en el puerto 5432.

Los endpoints de incidencias y resumen devolvieron
HTTP 200 tras la corrección.

Se añadió un icono SVG al backoffice.

La auditoría final de Best Practices mejoró
de 96 a 100 puntos.

Las 75 pruebas automatizadas del backoffice
se ejecutaron correctamente.
