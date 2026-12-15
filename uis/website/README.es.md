# Web pública de Nexova Solutions

Sitio estático de dos páginas que materializa la presencia pública de **Nexova Solutions** (consultora de RRHH y selección de talento, 2011, Valencia + Miami) tal y como se describe en [`BRIEFING.es.md`](../../BRIEFING.es.md): una _landing_ comercial y un formulario de solicitud de talento para empresas cliente.

> _English version: [README.md](./README.md)._

## Objetivo

- Dar a conocer las tres líneas de servicio: **headhunting**, **outsourcing de equipos de soporte** y **formación corporativa**.
- Convertir visitas en leads cualificados mediante un formulario accesible con validación en tiempo real.
- Servir de base SEO/GEO con marcado **Schema.org** (`EmploymentAgency` + `WebSite`).

## Stack

| Pieza             | Versión   | Por qué                                                                    |
| ----------------- | --------- | -------------------------------------------------------------------------- |
| **Tailwind CSS**  | 4.x (CLI) | Configuración _CSS-first_ con `@theme`; sin `tailwind.config.js`.          |
| **http-server**   | 14.x      | Servidor estático sin build para probar en Codespaces.                     |
| **jsdom**         | 31.x      | Ejecuta `validation.js` contra el HTML real en Node (tests sin navegador). |
| **html-validate** | 11.x      | Validación de especificación HTML5 + reglas ARIA.                          |

No hay framework, ni bundler, ni transpilador: HTML, CSS y JS nativos.

## Puesta en marcha

```bash
cd uis/website
npm install            # instala Tailwind CLI, http-server y las herramientas de verificación
npm run css:build      # compila input.css -> dist/output.css
npm run serve          # http-server . -p 3000 -a 0.0.0.0 -c-1
```

El sitio queda en **http://localhost:3000/index.html**.

> **Codespaces:** en la pestaña _Ports_ hay que poner el puerto `3000` en visibilidad **Public** para poder pasar auditorías externas (PageSpeed Insights, Lighthouse web).

Durante el desarrollo:

```bash
npm run css:watch      # recompila Tailwind al guardar
```

## Verificación

```bash
npm run audit          # auditoría estática propia (contratos entre HTML, ARIA y JS)
npm run lint:html      # html-validate sobre ambas páginas
npm test               # 31 pruebas de comportamiento con jsdom
npm run check          # las tres cosas + recompilación del CSS
```

Resultado esperado de `npm run check`:

```
110 comprobaciones, 0 fallo(s).
31 prueba(s) superada(s), 0 fallo(s).
Done in ~200ms
```

### Qué cubre `scripts/audit.js`

Auditoría sin dependencias que verifica los contratos que se rompen silenciosamente al editar HTML:

- IDs duplicados.
- Destinos existentes para `aria-describedby`, `aria-labelledby` y `aria-controls`.
- Todo `<label for="...">` apunta a un control real.
- Todo control tiene nombre accesible (por `for`, por `aria-label`/`aria-labelledby` o por `<label>` envolvente).
- Jerarquía de encabezados: un solo `h1`, sin saltos de nivel.
- Todo `<img>` tiene `alt`.
- El JSON-LD parsea y cada nodo declara `@type`.
- Contrato del formulario: los 18 campos, sus huecos de error, `#form-status`, `#form-reset`, el contador y `validation.js` con `defer`.
- **Cobertura del CSS compilado:** cada clase usada en el HTML existe en `dist/output.css` (detecta el clásico «añadí una clase y olvidé recompilar»). Se compara contenido, no fechas: Tailwind no reescribe el fichero si el resultado no cambia.

### Qué cubre `scripts/test-validation.js`

Carga `application.html` y `validation.js` en jsdom y ejercita el comportamiento real: inicialización, validación al salir del campo, bloqueo del envío, mensajes de éxito y reset.

## Mapa de archivos

```
uis/website/
├── index.html               # Landing: servicios, método, sectores, contacto
├── application.html         # Formulario de solicitud de talento (3 fieldsets, 18 campos)
├── input.css                # Fuente de Tailwind: tokens @theme + base + utilidades
├── styles.css               # Solo lo que Tailwind no cubre (print, contador, inputs)
├── validation.js            # Validación en tiempo real + gestión de envío
├── dist/
│   └── output.css           # CSS compilado y minificado (SÍ se versiona)
├── assets/
│   ├── logo-mark.svg        # Marca de 40×40
│   └── hero-shortlist.svg   # Ilustración del hero
├── scripts/
│   ├── audit.js             # Auditoría estática
│   └── test-validation.js   # Suite de pruebas con jsdom
├── .htmlvalidate.json       # Configuración de html-validate
└── .gitignore               # node_modules/, logs
```

> **Importante:** `dist/output.css` **se commitea** (es el CSS que sirve la web, no hay build en producción); `node_modules/` **no**.

## Contrato del formulario

Cada campo validado cumple tres invariantes que `audit.js` verifica y que hay que mantener al añadir campos:

1. **`name` = `id`** — el mismo identificador, para que `validation.js` encuentre el control por nombre.
2. **`aria-describedby="<name>-error"`** — apunta al contenedor de error del campo.
3. **`<p id="<name>-error" role="alert" class="... hidden ...">`** — `validation.js` alterna la clase `hidden` y marca `aria-invalid="true"`, lo que activa la variante Tailwind `aria-[invalid=true]:border-red-600`.

Excepciones deliberadas (`budgetRange`, `howDidYouFindUs`, `newsletterOptIn`): nunca pueden fallar, así que no llevan hueco de error. `contactRole` es opcional pero sí valida una longitud máxima de 80 caracteres.

**Degradación elegante:** el atributo `novalidate` **no** está en el HTML. Lo inyecta `validation.js` al arrancar. Si el JS falla en cargar, el navegador valida de forma nativa con `required`, `minlength` y `maxlength`.

## Decisiones de diseño

- **Mobile-first:** los estilos base son de móvil; `sm:`, `md:` y `lg:` añaden complejidad. No hay media queries escritas a mano.
- **Accesibilidad:** enlace de salto al contenido, `<fieldset>`/`<legend>`, grupos de radios con `role="radiogroup"`, `role="alert"` por campo, `role="status"` para el resultado global, `aria-live` en el contador y foco gestionado al primer campo inválido.
- **Contraste:** la paleta `navy`/`brand` está elegida para superar 4.5:1 en texto normal.
- **Movimiento reducido:** `@media (prefers-reduced-motion: reduce)` desactiva transiciones y scroll suave.
- **SEO:** `lang="es"`, canonical, Open Graph, Twitter Card y JSON-LD con `EmploymentAgency` (fundación 2011, 120 empleados, sedes de Valencia y Miami, tres servicios) más `WebSite`.

## Datos de contacto

Los teléfonos, el correo y el dominio canónico son **provisionales** y están centralizados para su sustitución:

| Dato              | Valor actual                        |
| ----------------- | ----------------------------------- |
| Teléfono Valencia | `+34 960 000 000`                   |
| Teléfono Miami    | `+1 (305) 000-0000`                 |
| Correo            | `hola@nexova-solutions.com`         |
| Dominio canónico  | `https://www.nexova-solutions.com/` |

Sustitúyelos en `index.html` (sección `#contacto` y JSON-LD), `application.html` (aside) y las etiquetas `canonical`/`og:url` de ambas páginas.
