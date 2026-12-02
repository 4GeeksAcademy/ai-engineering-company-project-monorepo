# HITO 1 - Desglose de Fases y Validación

**Empresa:** Brasaland - Cadena de restaurantes de cocina a la brasa (14 locales en Colombia y Estados Unidos)

**Objetivo del Hito 1:** Crear el primer punto de contacto digital profesional de Brasaland: un sitio web público con landing page y formulario de captación de personas interesadas.

---

## 📋 RESUMEN EJECUTIVO DEL DESGLOSE

Este Hito se divide en **4 fases principales**, cada una con sus propios pasos, criterios de aceptación y prompts de validación para que tú controles el avance:

1. **FASE 1:** Configuración inicial del proyecto y estructura base HTML
2. **FASE 2:** Diseño de la Landing Page con Tailwind CSS
3. **FASE 3:** Implementación del Formulario de Aplicación
4. **FASE 4:** Validación completa, SEO, Accesibilidad y deployment

---

## 🔧 FASE 1: Configuración Inicial y Estructura HTML Base

### Objetivo
Crear la estructura de proyecto, el archivo index.html semántico y establecer un servidor local funcional en Codespaces.

### Paso 1: Usar la raíz del proyecto para los archivos del sitio
- [ ] Confirmar que los archivos del sitio se encuentran en la raíz del proyecto

**Prompt para construir este paso:**
```
Usa la raíz del repositorio para los archivos del sitio. No crees una carpeta
`website`.
```

---

### Paso 2: Crear archivo `index.html` con estructura HTML5 semántica básica
- [ ] Crear archivo `index.html` en la raíz del proyecto
- [ ] Incluir doctype, html, head y body
- [ ] Meta tags esenciales: charset, viewport, description

**Prompt para construir este paso:**
```
Crea el archivo index.html en la raíz del proyecto con:
- Declaración DOCTYPE HTML5
- Meta tags: charset=UTF-8, viewport content="width=device-width, initial-scale=1.0", description
- Tags semánticas: <html>, <head>, <body>
- Una estructura base vacía pero completa
```

---

### Paso 3: Crear archivo `application.html` (vacío por ahora, solo estructura)
- [ ] Crear archivo `application.html` en la raíz del proyecto
- [ ] Mismo template base que `index.html`

**Prompt para construir este paso:**
```
Crea el archivo application.html en la raíz del proyecto con la misma estructura base que index.html:
- Declaración DOCTYPE HTML5
- Meta tags: charset, viewport, description
- Tags semánticas
- Body vacío por ahora
Este archivo será la página del formulario más adelante.
```

---

### Paso 4: Crear archivo `validation.js` (vacío por ahora)
- [ ] Crear archivo `validation.js` en la raíz del proyecto

**Prompt para construir este paso:**
```
Crea un archivo validation.js vacío en la raíz del proyecto.
Este archivo contendrá la lógica de validación del formulario en las próximas fases.
Incluye un comentario inicial explicando su propósito.
```

---

### Paso 5: Crear archivo `styles.css` (opcional, solo si Tailwind CDN no es suficiente)
- [ ] Crear archivo `styles.css` en la raíz del proyecto
- [ ] Archivo vacío por ahora (Tailwind CDN será suficiente para esta tarea)

**Prompt para construir este paso:**
```
Crea un archivo styles.css vacío en la raíz del proyecto.
Este archivo se usará solo si Tailwind CDN no es suficiente para algún estilo personalizado.
Por ahora estará vacío.
```

---

### Paso 6: Verificar que el servidor levanta correctamente con `npx http-server`
- [ ] Verificar que http-server está disponible
- [ ] Ejecutar comando desde la raíz del proyecto
- [ ] Verificar que el servidor levanta en puerto 3000
- [ ] Acceder a `http://localhost:3000` y ver index.html

**Prompt para construir este paso:**
```
Desde la raíz del proyecto, ejecuta:
npx http-server . -p 3000 -a 0.0.0.0

Verifica que:
1. El servidor se inicia sin errores
2. Escucha en puerto 3000
3. Puedes acceder a http://localhost:3000 en tu navegador
4. Se muestra el contenido del index.html
5. El servidor es accesible desde 0.0.0.0 (compatible con Codespaces)

Este comando directo es el que usarás para levantar el servidor durante todo el desarrollo.
Para detener el servidor: Ctrl+C
```

---

### Criterios de Aceptación para FASE 1
- [ ] Los archivos del sitio están en la raíz del proyecto
- [ ] `index.html` tiene estructura HTML5 completa y semántica
- [ ] `index.html` incluye meta tags esenciales
- [ ] `application.html` existe con estructura base
- [ ] `validation.js` existe (vacío pero presente)
- [ ] `styles.css` existe (vacío por ahora)
- [ ] `npx http-server . -p 3000 -a 0.0.0.0` levanta servidor sin errores en Codespaces
- [ ] Se puede acceder a `http://localhost:3000` localmente

### Preguntas a validar para FASE 1

Cuando termines los pasos de FASE 1, hazte estas preguntas para verificar:

- ¿Están los archivos del sitio en la raíz del proyecto?
- ¿Contiene todos los archivos necesarios (index.html, application.html, validation.js, styles.css)?
- ¿El index.html tiene estructura HTML5 correcta con doctype, meta tags y body?
- ¿Se puede ejecutar `npx http-server . -p 3000 -a 0.0.0.0` sin errores?
- ¿Se puede acceder a `http://localhost:3000` y ver la página?
- ¿El servidor es accesible desde 0.0.0.0 (compatible con Codespaces)?
- ¿Los archivos están en la ubicación correcta?
- ¿Falta algo por corregir o ajustar?

---

## 🎨 FASE 2: Diseño de la Landing Page con Tailwind CSS

### Objetivo
Construir una landing page profesional con Tailwind CSS que presente Brasaland, sus características y llame a la acción hacia el formulario de aplicación.

#### Paso 1: Incluir Tailwind CSS
- [ ] Añadir link del CDN de Tailwind al `<head>` de `index.html`
- [ ] Incluir variables CSS personalizadas para colores de marca (opcional pero recomendado)

**Prompt para construir este paso:**
```
Añade a la sección <head> de index.html:
1. Link CDN de Tailwind CSS (versión más reciente)
   <script src="https://cdn.tailwindcss.com"></script>
2. (Opcional) Script de configuración personalizada para colores de Brasaland
   Por ejemplo: colores primarios relacionados con la marca (rojo, naranja, etc.)
3. Verifica que Tailwind se carga correctamente abriendo DevTools (F12)
```

---

#### Paso 2: Crear el Header
- [ ] Implementar `<header>` con estructura semántica
- [ ] Incluir logo/nombre de Brasaland. Utiliza para el logo la imagen en /images/Logo Brasaland.png
- [ ] Crear `<nav>` con links internos (Inicio, Características, Contacto, Formulario)
- [ ] Hacer el header sticky o fixed con Tailwind
- [ ] Asegurar que el header sea responsive (menú hamburguesa en móvil si lo prefieres)
- [ ] Aplicar estilos profesionales (colores, tipografía, espaciado)

**Prompt para construir este paso:**
```
Crea un header profesional para Brasaland:
1. Estructura HTML:
   <header> con <nav> adentro
   Logo/nombre "Brasaland" a la izquierda. Utiliza para el logo la imagen en /images/Logo Brasaland.png
   Links: Inicio, Características, Contacto, Formulario
   
2. Estilos Tailwind:
   - Header sticky o fixed (prueba sticky primero)
   - Fondo color profesional (ej: bg-slate-900, bg-orange-900)
   - Texto blanco o contraste alto
   - Padding y espaciado adecuados
   - Responsive: stacked en móvil, horizontal en escritorio
   
3. Link "Formulario" debe apuntar a application.html
4. No uses CSS personalizado, solo clases Tailwind
```

---

#### Paso 3: Crear la Sección Hero
- [ ] Implementar una sección hero con:
  - Headline principal que capture la propuesta de Brasaland
  - Subheadline explicativo
  - Call-to-action (CTA) principal que enlace al formulario
  - Imagen/video o fondo visual atractivo
- [ ] Usar diseño mobile-first (responsive desde 320px)
- [ ] Aplicar contraste suficiente para accesibilidad
- [ ] Incluir padding y margin adecuados con Tailwind

**Prompt para construir este paso:**
```
Crea una sección hero profesional para Brasaland:

1. Contenido:
   - Headline: "Brasaland - Cocina a la Brasa desde 2008" (o similar)
   - Subheadline: "Comida que sabe igual en Medellín y Miami. Servicio cálido. Cocina rápida."
   - CTA Principal: Botón "Únete a Nuestro Equipo" enlazando a application.html
   
2. Diseño:
   - Fondo visual: color sólido profesional, gradiente, o imagen (con overlay para texto)
   - Altura: 400-500px en escritorio, escalable en móvil
   - Texto centrado o alineado a la izquierda
   - Padding y márgenes proporcionales con Tailwind
   
3. Responsive:
   - Móvil (320px): altura menor, texto más pequeño, botón full-width
   - Tablet (768px): altura media, layout equilibrado
   - Escritorio (1200px+): altura total, layout optimizado
   
4. Accesibilidad:
   - Contraste texto/fondo mínimo 4.5:1
   - Botón con padding claro, cursor: pointer
```

---

#### Paso 4: Crear Secciones de Contenido (mín. 2 adicionales)
Elige al menos 2 de las siguientes según el contexto de Brasaland:
- [ ] **Características Principales:** Destaca 3-4 fortalezas (comida consistente, servicio rápido, etc.)
- [ ] **Beneficios:** ¿Por qué elegir Brasaland? (experiencia, calidad, tradición, expansión internacional)
- [ ] **Cómo Funciona:** Pasos para trabajar/colaborar con Brasaland
- [ ] **Nuestra Experiencia:** 15+ años, 14 locales, dos países
- [ ] **Equipo/Visión:** Mariana Restrepo y la visión de Brasaland Digital

Cada sección debe:
- [ ] Tener una estructura clara con headline y descripción
- [ ] Usar cards, grillas o layouts apropiados
- [ ] Incluir iconos o imágenes descriptivas (con alt tags)
- [ ] Ser fully responsive

**Prompt para construir este paso:**
```
Crea 2 secciones adicionales de contenido:

OPCIÓN A - Características Principales:
  - Headline: "¿Por Qué Brasaland?"
  - 4 cards con:
    * Comida Consistente (mismos estándares en 14 locales)
    * Servicio Cálido (experiencia atenta y profesional)
    * Cocina Rápida (eficiencia operativa)
    * Expansión Internacional (éxito en dos mercados)
  - Cada card: ícono + título + descripción
  
OPCIÓN B - Nuestra Experiencia:
  - Headline: "15 Años de Excelencia"
  - Estadísticas:
    * "Fundada en 2008"
    * "14 restaurantes en dos países"
    * "115 colaboradores"
    * "6M USD en facturación anual"
  - Layout: Grilla (2x2 en móvil/tablet, 1x4 en escritorio)

Implementa 2 combinaciones que creas más relevantes.
Usa cards con Tailwind, colores consistentes, espaciado uniforme.
Responsive en todos los tamaños de pantalla.
```

---

#### Paso 5: Crear el Footer
- [ ] Implementar `<footer>` con:
  - Información de contacto (email, teléfono, ubicaciones)
  - Links útiles (LinkedIn, sitio web, etc.)
  - Copyright y créditos
  - Link al formulario de aplicación
- [ ] Usar dos o tres columnas en escritorio, stack en móvil
- [ ] Aplicar estilos coherentes con el resto del sitio

**Prompt para construir este paso:**
```
Crea un footer profesional para Brasaland:

1. Contenido (3 columnas en escritorio):
   
   Columna 1 - Contacto:
   - Email: info@brasaland.com
   - Teléfono: +57 (Colombia) | +1 (Florida)
   - Ubicaciones: Medellín | Miami
   
   Columna 2 - Enlaces Rápidos:
   - Inicio
   - Características
   - Formulario de Aplicación
   - Política de Privacidad
   
   Columna 3 - Redes Sociales:
   - LinkedIn
   - Instagram
   - Facebook
   
   Fila Inferior:
   - Copyright: "© 2024 Brasaland. Todos los derechos reservados."
   - Crédito a Brasaland Digital

2. Diseño Tailwind:
   - Fondo oscuro (ej: bg-slate-900, bg-gray-900)
   - Texto claro (white, gray-300)
   - Tres columnas en escritorio (lg:), stack en móvil
   - Separadores visuales si es necesario
   - Padding y espaciado uniforme
   
3. Responsive:
   - Móvil: 1 columna, centered
   - Tablet: 2-3 columnas
   - Escritorio: 3 columnas + fila copyright
```

---

#### Paso 6: Añadir Accesibilidad Semántica
- [ ] Usar etiquetas HTML semánticas correctas (<section>, <article>, <nav>, <header>, <footer>)
- [ ] Añadir etiquetas `<alt>` descriptivas a todas las imágenes
- [ ] Implementar atributos ARIA donde sea necesario (ej: aria-label)
- [ ] Verificar orden de elementos lógico y jerárquico

**Prompt para construir este paso:**
```
Revisa y mejora la accesibilidad semántica de tu landing page:

1. Etiquetas HTML semánticas:
   - Verifica que usas <header>, <nav>, <main>, <section>, <article>, <footer>
   - No ueses <div> genéricos para contenedores principales
   - Estructura jerárquica clara y lógica

2. Imágenes:
   - Todas deben tener atributo alt descriptivo
   - Ej: alt="Logo de Brasaland con nombre y ubicaciones"
   - Nunca dejar alt="" salvo que sea imagen puramente decorativa

3. Atributos ARIA:
   - <nav> con aria-label="Navegación principal"
   - Iconos con aria-label si no tienen texto visible
   - Botones con aria-label si es necesario aclarar su función

4. Verificación:
   - Lee tu HTML de arriba a abajo
   - ¿Tiene sentido sin CSS?
   - ¿El orden de elementos es lógico?
```

---

#### Paso 7: Implementar Schema.org
- [ ] Añadir marcado JSON-LD con tipo `Organization` o `LocalBusiness`
- [ ] Incluir propiedades: nombre, descripción, logo, contacto, ubicaciones
- [ ] Validar con Google's Structured Data Testing Tool

**Prompt para construir este paso:**
```
Añade Schema.org JSON-LD a index.html dentro de <head>:

Estructura básica:
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Organization",
  "name": "Brasaland",
  "description": "Cadena de restaurantes de cocina a la brasa con 14 locales en Colombia y Estados Unidos",
  "logo": "https://[tu-dominio]/logo.png",
  "contactPoint": {
    "@type": "ContactPoint",
    "telephone": "+57-1-XXXXXXX",
    "contactType": "Customer Service"
  },
  "address": [
    {
      "@type": "PostalAddress",
      "streetAddress": "Calle Principal 123",
      "addressLocality": "Medellín",
      "addressCountry": "CO"
    },
    {
      "@type": "PostalAddress",
      "streetAddress": "Main Street 456",
      "addressLocality": "Miami",
      "addressCountry": "US"
    }
  ],
  "founded": "2008",
  "numberOfEmployees": "115"
}
</script>

Luego valida en:
https://search.google.com/structured-data/testing-tool
```

---

#### Paso 8: Responsive Design & Mobile-First
- [ ] Usar breakpoints de Tailwind (sm:, md:, lg:, xl:)
- [ ] Diseño mobile-first (estilos base para móvil, ampliaciones con breakpoints)
- [ ] Testear en:
  - Móvil (320px - 480px)
  - Tablet (768px - 1024px)
  - Escritorio (1200px+)
- [ ] Verificar que no hay overflow, layouts rotos ni texto ilegible

**Prompt para construir este paso:**
```
Verifica que tu landing page es completamente responsive:

1. Testea en diferentes breakpoints:
   - Móvil pequeño (320px): iPhone SE, iPhone 12 mini
   - Móvil normal (375px): iPhone 12, Pixel 5
   - Móvil grande (425px): iPhone 12 Pro Max
   - Tablet (768px): iPad Mini
   - Tablet grande (1024px): iPad Pro 11"
   - Escritorio (1280px): Pantalla estándar
   - Escritorio grande (1920px): Monitor full HD

2. Verificar en cada tamaño:
   - ¿No hay overflow horizontal?
   - ¿El texto es legible?
   - ¿Los botones son clickeables?
   - ¿Las imágenes se escalan correctamente?
   - ¿El espaciado (padding/margin) es proporcional?

3. Usar breakpoints Tailwind:
   - sm: (640px)
   - md: (768px)
   - lg: (1024px)
   - xl: (1280px)
   - 2xl: (1536px)
   
   Ej: class="text-sm md:text-base lg:text-lg"

4. Mobile-first:
   - Estilos base para móvil
   - Ampliaciones con md:, lg:, xl:
   - No uses max-width, usa min-width con breakpoints
```

---

### Criterios de Aceptación para FASE 2
- [ ] Landing page tiene header, hero, 2+ secciones de contenido y footer
- [ ] Todos los estilos usan Tailwind CSS (sin CSS personalizado excepto si es absolutamente necesario)
- [ ] Diseño es completamente responsive y mobile-first
- [ ] Todas las imágenes tienen alt tags descriptivos
- [ ] Se usa HTML semántico (<section>, <article>, <nav>, etc.)
- [ ] Atributos ARIA están presentes donde mejoran accesibilidad
- [ ] Schema.org está implementado y validado
- [ ] El sitio es visualmente coherente y profesional
- [ ] Los colores tienen suficiente contraste para accesibilidad

### Preguntas a validar para FASE 2

Cuando termines los pasos de FASE 2, hazte estas preguntas para verificar:

- ¿El Tailwind CSS está cargado correctamente? (verifica en DevTools)
- ¿El header es responsive y tiene navegación clara?
- ¿La sección hero presenta claramente la propuesta de Brasaland con CTA visible?
- ¿Hay al menos 2 secciones adicionales (características, beneficios, etc.) bien estructuradas?
- ¿El footer tiene información de contacto y links útiles?
- ¿Todo está estilizado con Tailwind CSS sin CSS personalizado innecesario?
- ¿El diseño es responsive en móvil (320px), tablet (768px) y escritorio (1200px)?
- ¿Todas las imágenes tienen alt tags descriptivos?
- ¿Se usa HTML semántico (<section>, <article>, <nav>, <header>, <footer>)?
- ¿El Schema.org está presente y valida en Google's tool?
- ¿El contraste de colores cumple estándares de accesibilidad (4.5:1)?
- ¿Hay algo que falta o debe mejorarse?

---

### Paso adicional de FASE 2: Publicar y comprobar la landing en Codespaces

Haz estos pasos cuando quieras obtener una URL pública de la landing, antes de empezar FASE 3.

#### 1. Iniciar el servidor desde la raíz del repositorio

En una terminal de Codespaces, desde la raíz del repositorio, ejecuta:

```bash
npx http-server . -p 3000 -a 0.0.0.0
```

Deja la terminal y el servidor en ejecución mientras pruebas la página. Codespaces normalmente detecta y reenvía el puerto cuando el servidor empieza a escuchar.

> **Aviso de acceso público:** cualquier persona que tenga la URL de un puerto público puede acceder a la aplicación sin autenticarse. Además, `http-server .` sirve los archivos de la carpeta actual: en este proyecto, la raíz del monorepo. Antes de continuar, confirma que todo archivo servido desde esa raíz puede ser accesible públicamente. Si hay archivos que no deben exponerse, no cambies este puerto a Public con ese comando; primero configura una vista previa que solo sirva los archivos públicos del sitio.

#### 2. Cambiar la visibilidad del puerto a Public

1. En VS Code, abre la pestaña **Ports** del panel inferior.
2. Busca el puerto `3000`. Si no aparece, usa **Forward a Port** e introduce `3000`.
3. Abre el menú contextual del puerto y selecciona **Port Visibility** → **Public**.
4. Si la opción Public no aparece, la organización puede tener restringido el acceso público; consulta su configuración antes de continuar.

#### 3. Copiar y probar la URL pública

1. Copia la dirección reenviada que muestra la pestaña **Ports**; usa la dirección generada por Codespaces, no la construyas manualmente. Suele tener un formato parecido a `https://<nombre-del-codespace>-3000.app.github.dev`.
2. Abre la URL en una ventana privada o en un dispositivo fuera de la sesión de Codespaces.
3. Comprueba que carga la landing, que el logo y los estilos aparecen correctamente y que los enlaces funcionan.
4. Recuerda que la página solo estará disponible mientras el Codespace y el servidor sigan activos.

#### 4. Registrar la URL

Cuando la prueba externa funcione, pega la URL real en el elemento **“Especificar un enlace URL pública de Codespaces”** de `Hito1.md` y marca ese checkbox. No lo marques si solo funciona dentro de tu sesión.

**Referencia oficial:** [Reenvío de puertos en Codespaces](https://docs.github.com/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace).

---

## 📝 FASE 3: Implementación del Formulario de Aplicación

### Objetivo
Crear la página `application.html` con un formulario funcional, tipos de input apropiados, validación visual y lógica de validación en JavaScript.

### Información Requerida del Formulario (basada en BRIEFING.md)

Según el contexto de Brasaland Digital, el formulario debe capturar:

**Datos Personales:**
- [ ] Nombre completo
- [ ] Email
- [ ] Teléfono
- [ ] País (Colombia / Estados Unidos)

**Información Profesional:**
- [ ] Área de Interés (ej: Operaciones, Marketing Digital, RRHH, Tecnología, Formación)
- [ ] Experiencia previa (años de experiencia)
- [ ] LinkedIn (opcional)

**Información Específica:**
- [ ] ¿Qué tipo de oportunidad te interesa? (Empleado, Consultor, Partner)
- [ ] Breve descripción de tu experiencia
- [ ] Disponibilidad para comenzar

#### Paso 1: Crear la estructura HTML del formulario
- [ ] Crear `application.html` con misma estructura base que `index.html`
- [ ] Incluir header y footer consistentes con la landing page
- [ ] Crear un `<main>` con el formulario centrado
- [ ] Usar `<form>` con atributo `id="applicationForm"`

**Prompt para construir este paso:**
```
Crea la estructura base del application.html:

1. Copia la estructura de index.html (DOCTYPE, meta tags, header, footer)
2. En el <body>, añade:
   <main>
     <div class="container mx-auto px-4 py-12">
       <h1>Únete a Nuestro Equipo</h1>
       <form id="applicationForm">
         <!-- Los campos irán aquí -->
       </form>
     </div>
   </main>
3. Asegúrate que el header y footer sean idénticos al de index.html
4. El formulario debe estar centrado y con padding adecuado
```

---

#### Paso 2: Implementar campos del formulario
- [ ] Agrupar campos con `<fieldset>` y `<legend>` según secciones (personal, profesional, etc.)
- [ ] Crear campos con tipos HTML5 apropiados
- [ ] Asociar `<label>` correctamente con cada input (atributo `for`)
- [ ] Marcar campos obligatorios con atributo `required`
- [ ] Adicionar atributos `name`, `id` y `placeholder` apropiados

**Prompt para construir este paso:**
```
Implementa los campos del formulario con estructura semántica:

Sección 1: Datos Personales (fieldset + legend)
  - Nombre Completo:
    <input type="text" name="nombre" id="nombre" required 
           placeholder="Ej: Juan García">
  - Email:
    <input type="email" name="email" id="email" required 
           placeholder="tu@email.com">
  - Teléfono:
    <input type="tel" name="telefono" id="telefono" required 
           placeholder="+57 (Colombia) o +1 (USA)">
  - País:
    <select name="pais" id="pais" required>
      <option value="">Selecciona tu país</option>
      <option value="colombia">Colombia</option>
      <option value="usa">Estados Unidos</option>
    </select>

Sección 2: Información Profesional (fieldset + legend)
  - Área de Interés:
    <select name="area" id="area" required>
      <option value="">Selecciona tu área</option>
      <option value="operaciones">Operaciones de Restaurante</option>
      <option value="marketing">Marketing y Experiencia Digital</option>
      <option value="rrhh">Personas y Cultura</option>
      <option value="tecnologia">Tecnología</option>
      <option value="formacion">Formación y Estándares</option>
    </select>
  - Años de Experiencia:
    <input type="number" name="experiencia" id="experiencia" required 
           min="0" max="70" placeholder="Ej: 5">
  - LinkedIn (Opcional):
    <input type="url" name="linkedin" id="linkedin" 
           placeholder="https://linkedin.com/in/tunombre">

Sección 3: Información Específica (fieldset + legend)
  - Tipo de Oportunidad:
    <select name="oportunidad" id="oportunidad" required>
      <option value="">Selecciona tipo de oportunidad</option>
      <option value="empleado">Empleado a Tiempo Completo</option>
      <option value="consultor">Consultor/Asesor</option>
      <option value="partner">Partner Estratégico</option>
    </select>
  - Descripción de Experiencia:
    <textarea name="descripcion" id="descripcion" required 
              minlength="20" maxlength="500" 
              placeholder="Cuéntanos sobre tu experiencia..."></textarea>
  - Disponibilidad:
    <input type="date" name="disponibilidad" id="disponibilidad" required>

Instrucciones:
- Cada input/select tiene <label for="id">
- Campos obligatorios tienen atributo required
- Tipos HTML5 apropiados (email, tel, number, date, url)
- Placeholders descriptivos
```

---

#### Paso 3: Estilizar el formulario con Tailwind
- [ ] Crear layout responsive del formulario
- [ ] Estilizar inputs, labels, fieldsets y botones
- [ ] Implementar estados visuales
- [ ] Spaciado uniforme entre campos
- [ ] Buttons con estilos claros

**Prompt para construir este paso:**
```
Estiliza el formulario con Tailwind CSS:

1. Clases para Labels:
   <label class="block text-sm font-semibold text-gray-700 mb-2">

2. Clases para Inputs/Selects/Textareas:
   <input class="w-full px-4 py-2 border border-gray-300 rounded 
                  focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200
                  transition-colors">

3. Estados visuales:
   - Input válido: border-green-500
   - Input error: border-red-500 bg-red-50
   - Input disabled: bg-gray-100 cursor-not-allowed

4. Fieldsets:
   <fieldset class="mb-8 pb-6 border-b border-gray-200">
     <legend class="text-lg font-bold text-gray-900 mb-6">

5. Contenedor del formulario:
   - max-w-2xl (máximo ancho)
   - mx-auto (centrado)
   - Padding: px-4 py-12

6. Botones:
   - Enviar: bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded
   - Limpiar: bg-gray-300 hover:bg-gray-400 text-gray-900 px-8 py-3 rounded
   - Full-width en móvil (w-full), lado a lado en escritorio (flex gap-4)

7. Responsive:
   - Dos columnas en escritorio: grid grid-cols-2 gap-6
   - Una columna en móvil (default)
   - md: para breakpoint tablet
```

---

#### Paso 4: Crear validation.js
- [ ] Crear archivo `validation.js` vinculado en `application.html`
- [ ] Implementar validación para cada tipo de campo

**Prompt para construir este paso:**
````
Crea validation.js con funciones de validación:

Estructura base:
```javascript
// Objeto con reglas de validación
const validationRules = {
  nombre: {
    required: true,
    minLength: 3,
    pattern: /^[a-zA-ZáéíóúÁÉÍÓÚ\s]+$/ // solo letras y espacios
  },
  email: {
    required: true,
    pattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/ // email básico
  },
  telefono: {
    required: true,
    minLength: 10,
    maxLength: 15,
    pattern: /^[\d\s\-\+\(\)]+$/ // dígitos y caracteres permitidos
  },
  pais: {
    required: true
  },
  area: {
    required: true
  },
  experiencia: {
    required: true,
    type: 'number',
    min: 0,
    max: 70
  },
  linkedin: {
    // opcional
    pattern: /^https:\/\/(www\.)?linkedin\.com\// // si se proporciona, debe ser LinkedIn
  },
  oportunidad: {
    required: true
  },
  descripcion: {
    required: true,
    minLength: 20,
    maxLength: 500
  },
  disponibilidad: {
    required: true,
    type: 'date'
  }
};

// Función para validar un campo
function validateField(fieldName, value) {
  const rules = validationRules[fieldName];
  
  // Lógica de validación aquí
  // Retorna: { valid: true/false, error: "mensaje" }
}

// Función para validar todo el formulario
function validateForm() {
  // Itera todos los campos y valida
}

// Event listeners
document.getElementById('applicationForm').addEventListener('submit', (e) => {
  e.preventDefault();
  if (validateForm()) {
    // Mostrar éxito
  }
});
```
Implementa las reglas especificadas en el prompt anterior.
````

---

#### Paso 5: Implementar validación en tiempo real
- [ ] Validación al escribir (con debounce si es necesario)
- [ ] Validación al perder el foco (blur)
- [ ] Mostrar/ocultar mensajes de error dinámicamente
- [ ] Cambiar estilos de inputs según estado

**Prompt para construir este paso:**
````
Implementa validación en tiempo real:

1. Debounce helper (evita validar en cada keystroke):
   ```javascript
   function debounce(func, delay) {
     let timeout;
     return function(...args) {
       clearTimeout(timeout);
       timeout = setTimeout(() => func(...args), delay);
     };
   }
   ```

2. Para cada input/select, añade listeners:
   - blur: validar cuando pierde el foco
   - change: validar cuando cambia el valor
   - input: validar al escribir (con debounce de 500ms)

3. Ejemplo:
   ```javascript
   const nombreInput = document.getElementById('nombre');
   nombreInput.addEventListener('blur', () => {
     const result = validateField('nombre', nombreInput.value);
     showFieldError('nombre', result);
   });
   
   nombreInput.addEventListener('input', debounce(() => {
     const result = validateField('nombre', nombreInput.value);
     showFieldError('nombre', result);
   }, 500));
   ```

4. Función showFieldError(fieldName, result):
   - Si result.valid: quitar clase de error, mostrar check verde
   - Si !result.valid: añadir clase de error, mostrar mensaje
   - Cambiar estilos del input (border-color, background)
````

---

#### Paso 6: Mensajes de error específicos
- [ ] Crear mensajes claros para cada tipo de error
- [ ] Estilizar mensajes con color rojo, ícono, y posicionamiento visible
- [ ] Usar `<span>` o `<div>` con clase `.error-message` para consistencia

**Prompt para construir este paso:**
```
Implementa mensajes de error específicos:

1. HTML para cada campo (ejemplo nombre):
   <div class="mb-4">
     <label for="nombre" class="block text-sm font-semibold mb-2">Nombre Completo</label>
     <input type="text" id="nombre" name="nombre" required ... />
     <span id="errorNombre" class="error-message hidden text-red-600 text-sm mt-1"></span>
     <span id="successNombre" class="success-message hidden text-green-600 text-sm mt-1">✓</span>
   </div>

2. CSS/Tailwind para mensajes:
   .error-message.hidden { display: none; }
   .error-message:not(.hidden) { display: block; color: #dc2626; font-size: 0.875rem; }
   .success-message.hidden { display: none; }

3. Mensajes específicos por tipo de error:
   - nombre_required: "El nombre es obligatorio"
   - nombre_minLength: "El nombre debe tener al menos 3 caracteres"
   - nombre_pattern: "El nombre solo puede contener letras y espacios"
   - email_required: "El email es obligatorio"
   - email_pattern: "Por favor ingresa un email válido"
   - telefono_required: "El teléfono es obligatorio"
   - telefono_format: "El teléfono debe tener formato válido (10-15 dígitos)"
   - pais_required: "Por favor selecciona un país"
   - ... etc para cada campo

4. Función para mostrar error:
   function showError(fieldName, errorKey) {
     const errorElement = document.getElementById('error' + capitalize(fieldName));
     const message = errorMessages[errorKey];
     errorElement.textContent = message;
     errorElement.classList.remove('hidden');
   }
```

---

#### Paso 7: Lógica de envío del formulario
- [ ] Prevenir envío con `e.preventDefault()`
- [ ] Ejecutar validación completa antes de "envío"
- [ ] Si hay errores, mostrarlos y no permitir envío
- [ ] Si es válido, mostrar mensaje de éxito

**Prompt para construir este paso:**
````
Implementa la lógica de envío del formulario:

```javascript
document.getElementById('applicationForm').addEventListener('submit', (e) => {
  e.preventDefault();
  
  // 1. Limpiar todos los mensajes de error previos
  clearAllErrors();
  
  // 2. Validar cada campo
  const form = e.target;
  const formData = new FormData(form);
  let hasErrors = false;
  
  for (let [fieldName, value] of formData) {
    const result = validateField(fieldName, value);
    if (!result.valid) {
      showError(fieldName, result.errorKey);
      hasErrors = true;
    } else {
      showSuccess(fieldName);
    }
  }
  
  // 3. Si hay errores, no enviar
  if (hasErrors) {
    console.log("Formulario con errores");
    return;
  }
  
  // 4. Si es válido, mostrar éxito
  showSuccessMessage("¡Aplicación enviada con éxito!");
  
  // 5. Opcionalmente: guardar en localStorage para demo
  localStorage.setItem('applicationForm', JSON.stringify(Object.fromEntries(formData)));
  
  // 6. Opcionalmente: limpiar formulario después de 2 segundos
  setTimeout(() => {
    form.reset();
    clearAllVisualStates();
  }, 2000);
});
```

La función showSuccessMessage debe mostrar un modal o alert destacado.
````

---

#### Paso 8: Botón Limpiar Formulario
- [ ] Limpiar todos los campos a valores vacíos/default
- [ ] Limpiar todos los mensajes de error
- [ ] Resetear estilos visuales

**Prompt para construir este paso:**
```
Implementa el botón "Limpiar Formulario":

HTML:
<button type="reset" id="clearBtn" class="bg-gray-300 hover:bg-gray-400 ...">
  Limpiar Formulario
</button>

JavaScript:
// El atributo type="reset" maneja automáticamente el reset
// Pero añade un listener para limpiar también los mensajes de error

document.getElementById('clearBtn').addEventListener('click', () => {
  // Limpiar todos los mensajes de error
  document.querySelectorAll('.error-message').forEach(el => {
    el.classList.add('hidden');
    el.textContent = '';
  });
  
  // Limpiar todos los estilos de éxito
  document.querySelectorAll('.success-message').forEach(el => {
    el.classList.add('hidden');
  });
  
  // Limpiar clases de error en inputs
  document.querySelectorAll('input, select, textarea').forEach(el => {
    el.classList.remove('border-red-500', 'bg-red-50');
    el.classList.add('border-gray-300');
  });
  
  // El type="reset" ya limpió los valores
});
```

---

#### Paso 9: Accesibilidad del Formulario
- [ ] Todos los inputs tienen asociados correctamente con labels
- [ ] Usar `aria-invalid` y `aria-describedby` para errores
- [ ] Teclado navegable (Tab orden lógico)
- [ ] Mensajes de error anunciados con atributos ARIA
- [ ] Contraste de colores en estados de error

**Prompt para construir este paso:**
```
Mejora la accesibilidad del formulario:

1. Atributos ARIA para campos con error:
   - Cuando hay error: aria-invalid="true"
   - Conectar input con mensaje de error: aria-describedby="errorNombre"
   
   Ejemplo:
   <input id="nombre" aria-invalid="false" aria-describedby="errorNombre" ... />
   <span id="errorNombre" aria-live="polite" role="alert"> ... </span>

2. Cuando valides y encuentra error:
   - Actualiza aria-invalid a "true"
   - El span con aria-live="polite" anunciará el error a lectores de pantalla

3. Tab Order:
   - Por defecto, el orden de Tab debe ser lógico (top a bottom)
   - Si es necesario, usa tabindex="0" para elementos interactivos
   - Evita tabindex positivo (crea confusión)

4. Atributos role:
   - <form role="form"> (opcional, es redundante pero explícito)
   - Spans de error con role="alert" para anunciarse al lector de pantalla

5. Contraste de colores:
   - Error en rojo debe cumplir 4.5:1 con fondo
   - Usa #dc2626 (rojo Tailwind) sobre fondo blanco: cumple ✓
   - Verifica con WebAIM Contrast Checker

6. Validación visual + ARIA:
   - No solo colors: incluyetexto ("Error:", "Válido:")
   - Iconos con aria-hidden="true" (porque ya hay texto que lo describe)
   - Ej: <span aria-hidden="true">✗</span> <span>Campo requerido</span>
```

---

### Criterios de Aceptación para FASE 3
- [ ] Formulario tiene todos los campos especificados del BRIEFING.md
- [ ] Tipos de input HTML5 son apropiados (email, tel, number, date, etc.)
- [ ] Todos los inputs tienen label correctamente asociada
- [ ] Campos obligatorios están marcados con `required`
- [ ] Validación JavaScript funciona correctamente para todos los campos
- [ ] Mensajes de error son específicos y útiles
- [ ] Validación previene envío de datos inválidos
- [ ] Estados visuales (foco, error, éxito) son claros
- [ ] Botón Limpiar funciona correctamente
- [ ] Formulario es completamente responsive
- [ ] Accesibilidad: navegable por teclado, ARIA atributos presentes

### Preguntas a validar para FASE 3

Cuando termines los pasos de FASE 3, hazte estas preguntas para verificar:

- ¿El formulario tiene todos los campos requeridos (nombre, email, teléfono, país, área, experiencia, LinkedIn, oportunidad, descripción, disponibilidad)?
- ¿Los tipos de input HTML5 son apropiados (email, tel, number, date, url)?
- ¿Todos los inputs tienen etiqueta <label> correctamente asociada con for?
- ¿La validación JavaScript previene el envío con datos inválidos?
- ¿Los mensajes de error son específicos para cada tipo de validación?
- ¿Hay feedback visual en tiempo real mientras escribo o cambio de campo?
- ¿El botón 'Limpiar' funciona correctamente limpiando campos y mensajes?
- ¿El formulario se ve bien en móvil, tablet y escritorio?
- ¿Se puede navegar por el formulario usando solo teclado (Tab)?
- ¿Hay mensaje de éxito visible cuando el formulario es válido?
- ¿Los campos requeridos están marcados con required?
- ¿Hay estados visuales claros (foco, error en rojo, éxito en verde)?
- ¿Falta algo o debe mejorarse?

---

## ✅ FASE 4: Validación Completa, SEO, Accesibilidad y Deployment

### Objetivo
Realizar validaciones finales, asegurar SEO, accesibilidad, rendimiento y preparar el sitio para "ir público" con una URL de Codespaces.

### Pasos de esta fase

#### Paso 1: Validación de HTML y CSS
- [ ] Validar HTML en W3C Validator
- [ ] Validar CSS si lo hay
- [ ] Verificar que no hay errores de consola

**Prompt para construir este paso:**
```
Valida la estructura técnica de tu proyecto:

1. Validación HTML:
   - Abre https://validator.w3.org/
   - Ingresa la URL pública de Codespaces o copia/pega tu código HTML
   - Corrige cualquier error o warning
   - Busca especialmente:
     * Atributos mal cerrados
     * Elementos anidados incorrectamente
     * Atributos inválidos
     * Meta tags mal formados

2. Consola del Navegador (F12):
   - Abre tu sitio en http://localhost:3000
   - Presiona F12 → Console
   - ¿Hay errores JavaScript en rojo?
   - ¿Hay warnings de Tailwind?
   - Corrige cualquier error antes de continuar

3. Si usaste CSS personalizado:
   - Valida en https://jigsaw.w3.org/css-validator/
   - Corrige errores de CSS
```

---

#### Paso 2: Optimización de SEO
- [ ] Verificar meta tags completos
- [ ] Schema.org JSON-LD validado
- [ ] Open Graph tags (opcional pero recomendado)
- [ ] Validar con Google's Structured Data Tool

**Prompt para construir este paso:**
```
Optimiza el SEO de tu sitio:

1. Meta tags en <head> (ambas páginas):
   <title>Brasaland - Cadena de Restaurantes de Cocina a la Brasa</title>
   <meta name="description" content="Brasaland es una cadena de restaurantes de cocina a la brasa con 14 locales en Colombia y Estados Unidos. Únete a nuestro equipo digital.">
   <meta name="keywords" content="restaurantes, Brasaland, cocina a la brasa, empleos, Miami, Medellín">
   <meta name="viewport" content="width=device-width, initial-scale=1.0">
   <meta name="author" content="Brasaland Digital">

2. Open Graph (redes sociales):
   <meta property="og:title" content="Brasaland - Cadena de Restaurantes">
   <meta property="og:description" content="Únete a Brasaland Digital">
   <meta property="og:image" content="https://[tu-dominio]/logo.png">
   <meta property="og:type" content="website">

3. Schema.org JSON-LD (ya lo hiciste en FASE 2):
   - Valida en: https://search.google.com/structured-data/testing-tool
   - Ingresa la URL pública o copia el JSON
   - No debe tener errores

4. Twitter Card (opcional):
   <meta name="twitter:card" content="summary_large_image">
   <meta name="twitter:title" content="Brasaland">
   <meta name="twitter:description" content="Únete a nuestro equipo">
```

---

#### Paso 3: Verificación de Accesibilidad
- [ ] Validar con WAVE Tool
- [ ] Validar con Axe DevTools
- [ ] Verificar contraste de colores
- [ ] Testear navegación por teclado

**Prompt para construir este paso:**
```
Verifica la accesibilidad de tu sitio:

1. WAVE Tool (Web Accessibility Evaluation Tool):
   - Abre https://wave.webaim.org/
   - Ingresa tu URL pública de Codespaces
   - Busca errores (rojo):
     * Missing form labels
     * Missing alt text
     * Color contrast problems
   - Corrige todos los errores (rojo/naranja)
   - Los warnings (amarillo) son menos críticos

2. Axe DevTools (Chrome/Firefox Extension):
   - Instala: https://www.deque.com/axe/devtools/
   - Abre tu sitio y ejecuta Axe
   - Busca "Critical" y "Serious" issues
   - Corrige antes de continuar

3. Contraste de Colores:
   - Abre https://webaim.org/resources/contrastchecker/
   - Verifica cada combinación de color (texto + fondo):
     * Mínimo WCAG AA: 4.5:1
     * Ideal WCAG AAA: 7:1
   - Especialmente importante en:
     * Texto vs fondo landing page
     * Texto vs fondo formulario
     * Botones vs fondo
     * Mensajes de error (rojo)

4. Navegación por Teclado:
   - Abre tu sitio en localhost:3000
   - Presiona Tab varias veces
   - ¿Se puede navegar por todos los links y botones?
   - ¿Hay indicador visual de qué elemento tiene el foco?
   - ¿El orden es lógico (top-to-bottom)?
```

---

#### Paso 4: Optimización de Rendimiento
- [ ] Comprimir/optimizar imágenes
- [ ] Verificar velocidad de carga con PageSpeed Insights o Lighthouse
- [ ] Lazy loading en imágenes
- [ ] Verificar que no hay bloqueadores de rendering

**Prompt para construir este paso:**
```
Optimiza el rendimiento de tu sitio:

1. Optimización de Imágenes:
   - Si usaste imágenes, comprimirlas:
     * Herramienta online: https://tinypng.com/ o https://imagecompressor.com/
     * Formato: WebP es mejor que PNG/JPG
     * Tamaño: < 100KB por imagen
   - En HTML: usar srcset para diferentes tamaños
   - Lazy loading: <img loading="lazy" ...>

2. PageSpeed Insights:
   - Abre https://pagespeed.web.dev/
   - Ingresa tu URL pública de Codespaces
   - Objetivo: puntuación ≥ 80 (ideal 90+)
   - Si la URL de Codespaces no funciona, usa Lighthouse en DevTools

3. Lighthouse (Chrome DevTools):
   - Si PageSpeed Insights no funciona:
   - F12 → Lighthouse tab (en DevTools)
   - Click "Analyze page load"
   - Revisa: Performance, Accessibility, Best Practices, SEO
   - Captura screenshot del resultado

4. Recomendaciones típicas:
   - Minify CSS/JS (Tailwind ya es optimizado)
   - Remove unused CSS
   - Defer non-critical CSS
   - Compress images
   - Remove render-blocking resources
```

---

#### Paso 5: Testeo Funcional Completo
- [ ] Testear landing page en navegadores
- [ ] Testear en dispositivos/tamaños diferentes
- [ ] Testear funcionalidad del formulario
- [ ] Testear links y navegación

**Prompt para construir este paso:**
```
Realiza testeo funcional exhaustivo:

1. Navegadores Desktop:
   - Chrome/Chromium ✓
   - Firefox ✓
   - Safari (si tienes Mac) ✓
   - Edge ✓
   
   En cada uno, verifica:
   - Sitio se ve igual
   - Formulario funciona
   - Botones respondes
   - Console sin errores

2. Dispositivos/Pantallas (Chrome DevTools):
   - Toggle Device Toolbar (Ctrl+Shift+M)
   - iPhone SE (375x667)
   - iPhone 12 (390x844)
   - iPhone 14 Pro Max (430x932)
   - iPad (768x1024)
   - Desktop (1920x1080)
   
   En cada uno:
   - ¿Se ve bien?
   - ¿Sin overflow horizontal?
   - ¿Texto legible?
   - ¿Botones clickeables (tamaño ≥ 48px)?

3. Funcionalidad del Formulario:
   a) Validación individual:
      - Nombre vacío → error
      - Nombre < 3 caracteres → error
      - Email inválido → error
      - Teléfono < 10 dígitos → error
      - etc. (cada regla)
   
   b) Envío con datos válidos:
      - Llena todos los campos correctamente
      - Click "Enviar"
      - Debe mostrar mensaje de éxito
      - NO debe mostrar errores
   
   c) Intento de envío con datos inválidos:
      - Llena algunos campos con datos malos
      - Click "Enviar"
      - Debe mostrar errores para campos malos
      - Debe prevenir el envío (no ir a otra página)
   
   d) Botón Limpiar:
      - Llena el formulario
      - Click "Limpiar"
      - Todos los campos deben estar vacíos
      - Todos los mensajes de error deben desaparecer

4. Links y Navegación:
   - Header links → funcionan
   - Link "Formulario" → va a application.html
   - Link "Inicio" en formulario → vuelve a index.html
   - Footer links → funcionan
```

---

#### Paso 6: Documentación del Proyecto
- [ ] Crear/actualizar README.md
- [ ] Comentar código complejo

**Prompt para construir este paso:**
```
Crea documentación completa del proyecto:

Crea archivo README.md en /website/:

# Brasaland - Sitio Web Profesional

## Descripción
Sitio web profesional de Brasaland, una cadena de restaurantes de cocina a la brasa con 14 locales en Colombia y Estados Unidos.

## Requisitos
- Navegador web moderno
- Editor de código (VS Code, etc.)

## Instalación
No hay dependencias NPM. Solo necesitas:
\`\`\`bash
npx http-server . -p 3000 -a 0.0.0.0
\`\`\`

## Uso
1. Desde la carpeta /website, ejecuta en la terminal:
   \`\`\`bash
   npx http-server . -p 3000 -a 0.0.0.0
   \`\`\`
2. Abre http://localhost:3000 en tu navegador (o la URL de Codespaces si estás en un entorno de desarrollo remoto)
3. Navega entre index.html (landing) y application.html (formulario)

## Estructura
\`\`\`
/website
├── index.html                 # Landing page principal
├── application.html           # Formulario de aplicación
├── validation.js              # Lógica de validación
├── styles.css                 # Estilos CSS (solo si es necesario)
└── README.md                  # Este archivo
\`\`\`

## Tecnologías Usadas
- HTML5 semántico
- Tailwind CSS (CDN)
- Vanilla JavaScript
- Schema.org (JSON-LD)

## Accesibilidad
- Cumple con WCAG AA
- Navegable por teclado (Tab)
- Atributos ARIA
- Contraste de colores ≥ 4.5:1

## SEO
- Meta tags completos
- Schema.org para datos estructurados
- Mobile-first responsive design

## Testeo
### Validación HTML
- https://validator.w3.org/

### Validación Accesibilidad
- https://wave.webaim.org/
- Chrome DevTools → Axe DevTools

### Validación SEO
- https://search.google.com/structured-data/testing-tool

### Rendimiento
- https://pagespeed.web.dev/

## URL Pública (Codespaces)
[Pega aquí tu URL pública cuando sea público]

## Notas
- El formulario es una simulación (no envía datos a un servidor)
- Usa localStorage para guardar datos localmente (opcional)
- Tailwind CDN se carga desde CDN, no localmente
\`\`\`

Código JavaScript - Comentarios:
- Comenta funciones complejas
- Explica regex de validación
- Documenta parámetros de funciones
```

---

#### Paso 7: Deployment en Codespaces
- [ ] Configurar puerto 3000 como Public
- [ ] Obtener URL pública
- [ ] Testear URL pública
- [ ] Verificar que funciona completamente

**Prompt para construir este paso:**
```
Despliega tu sitio en Codespaces públicamente:

1. Configurar Puerto Público:
   - En tu espacio de Codespaces
   - Busca la pestaña "Ports" (lado inferior izquierdo)
   - Verás "Port 3000" con estado local/private
   - Haz clic en la visibilidad
   - Cambia a "Public"
   - Se generará una URL pública

2. Obtener la URL Pública:
   - En la pestaña Ports, verás la URL pública
   - Formato habitual: https://<nombre-del-codespace>-3000.app.github.dev
   - Cópiala

3. Testear la URL Pública:
   - Abre la URL en tu navegador
   - Verifica que:
     * Se carga correctamente
     * Los estilos (Tailwind) se cargan
     * El formulario funciona
     * Los links internos funcionan
     * Accesible desde fuera de Codespaces (tétalo desde tu teléfono con WiFi, por ej)

4. Captura de Pantalla (Opcional):
   - F12 → Lighthouse
   - Ejecuta "Analyze page load"
   - Captura screenshot del resultado
   - Adjunta a documentación
```

---

#### Paso 8: Checklist Final de Criterios de Aceptación
Antes de dar por completado el Hito, verifica todos estos checkboxes:

**Estructura y Semántica HTML:**
- [ ] HTML semántico (<section>, <article>, <nav>, <header>, <footer>)
- [ ] Alt tags descriptivos en todas las imágenes
- [ ] Labels correctamente asociadas con inputs
- [ ] Schema.org implementado y validado
- [ ] Estructura jerárquica lógica

**Diseño Responsive y Tailwind:**
- [ ] Sitio completamente responsive (móvil, tablet, escritorio)
- [ ] Comando `npx http-server . -p 3000 -a 0.0.0.0` funciona en Codespaces
- [ ] Mobile-first design
- [ ] Todos los estilos usan Tailwind (sin CSS personalizado innecesario)
- [ ] Breakpoints de Tailwind (sm:, md:, lg:) usados apropiadamente
- [ ] Diseño visualmente coherente y profesional
- [ ] Rendimiento: PageSpeed/Lighthouse score ≥ 80

**Accesibilidad:**
- [ ] Navegable completamente por teclado
- [ ] ARIA atributos donde sea necesario
- [ ] Contraste de colores WCAG AA mínimo
- [ ] Navegación lógica y predecible
- [ ] Mensajes de error anunciados apropiadamente

**Formulario y Validación:**
- [ ] Todos los campos especificados en BRIEFING.md presentes
- [ ] Tipos de input apropiados
- [ ] Validación JavaScript funciona correctamente
- [ ] Mensajes de error específicos y útiles
- [ ] Validación previene envío incorrecto
- [ ] Estados visuales claros (foco, error, éxito)
- [ ] Botón Limpiar funciona

**Adherencia al Contexto:**
- [ ] Landing page refleja contexto de Brasaland (restaurantes, 14 locales, dos países)
- [ ] Contenido concreto y coherente
- [ ] Campos del formulario coinciden con BRIEFING.md
- [ ] Reglas de validación específicas del dominio implementadas
- [ ] Tono profesional y consistente

**Prompt para construir este paso:**
```
Realiza la validación final completa:

Verifica TODOS estos items:

HTML y CSS:
☐ HTML válido en https://validator.w3.org/ (sin errores)
☐ Console del navegador sin errores (F12)
☐ Si hay CSS personalizado, validado en CSS Validator

SEO:
☐ Meta tags: title, description, viewport, author
☐ Schema.org JSON-LD validado
☐ Open Graph tags (opcional pero nice to have)

Accesibilidad:
☐ WAVE: sin errores críticos (https://wave.webaim.org/)
☐ Axe DevTools: sin critical/serious issues
☐ Contraste de colores: 4.5:1 mínimo (https://webaim.org/resources/contrastchecker/)
☐ Navegable completamente por teclado (Tab)
☐ ARIA atributos en inputs con error/success

Rendimiento:
☐ PageSpeed Insights ≥ 80 (https://pagespeed.web.dev/)
☐ O Lighthouse en DevTools ≥ 80

Responsividad:
☐ Se ve bien en 320px (móvil)
☐ Se ve bien en 768px (tablet)
☐ Se ve bien en 1200px+ (escritorio)
☐ Sin overflow horizontal en ningún tamaño

Funcionalidad:
☐ Landing page carga correctamente
☐ Formulario carga correctamente
☐ Validación funciona para cada campo
☐ Envío con datos válidos muestra éxito
☐ Envío con datos inválidos previene envío y muestra errores
☐ Botón Limpiar limpia campos y mensajes
☐ Todos los links funcionan
☐ Navegación lógica (teclado y mouse)

Contenido:
☐ Landing refleja Brasaland (restaurantes, 14 locales, dos países)
☐ Contenido es profesional y coherente
☐ Formulario captura la información correcta
☐ Tono es profesional y establecido

URL Pública:
☐ Sitio deployado en Codespaces como público
☐ URL pública es accesible desde fuera
☐ Funciona completamente en URL pública

Documentación:
☐ README.md creado con instrucciones
☐ Código comentado donde es complejo

Si TODOS los checkboxes están ✓, ¡HITO COMPLETADO! 🎉
```

---

### Criterios de Aceptación para FASE 4
- [ ] HTML válido en W3C Validator
- [ ] Meta tags SEO completos y validados
- [ ] Schema.org implementado y validado en Google's tool
- [ ] No hay errores críticos en WAVE o Axe DevTools
- [ ] Contraste de colores cumple WCAG AA (4.5:1)
- [ ] PageSpeed/Lighthouse score ≥ 80
- [ ] Sitio funciona en todos los navegadores principales
- [ ] Formulario valida correctamente en todos los campos
- [ ] Sitio funciona en URL pública de Codespaces
- [ ] README.md completado con instrucciones
- [ ] Todos los items del checklist final están completados

### Preguntas a validar para FASE 4

Cuando termines los pasos de FASE 4, hazte estas preguntas para verificar:

- ¿El HTML es válido sin errores en W3C Validator?
- ¿El Schema.org está presente y validado en Google's Structured Data Tool?
- ¿Los meta tags de SEO están completos (title, description, viewport)?
- ¿No hay errores críticos en WAVE o Axe DevTools?
- ¿El contraste de colores cumple WCAG AA (4.5:1 mínimo)?
- ¿PageSpeed Insights o Lighthouse muestra puntuación ≥ 80?
- ¿El sitio funciona en todos los navegadores principales (Chrome, Firefox, Safari, Edge)?
- ¿El formulario se valida correctamente en todos los campos?
- ¿Existe URL pública de Codespaces funcional y accesible?
- ¿El README.md tiene instrucciones claras de instalación y uso?
- ¿Se puede navegar por el sitio usando solo teclado?
- ¿Los links internos funcionan correctamente?
- ¿El sitio se ve bien en móvil, tablet y escritorio?
- ¿Todos los criterios de aceptación del Hito están cubiertos?
- ¿Hay algo que falta o debe mejorarse?

---

## 🎯 CRONOLOGÍA RECOMENDADA

Sigue esta secuencia:

```
SEMANA 1
├─ FASE 1 (Lunes): Setup inicial (1-2 horas)
│  └─ Validar con prompt de FASE 1
│
├─ FASE 2 (Martes-Miércoles): Landing page (6-8 horas)
│  └─ Validar con prompt de FASE 2
│
└─ FASE 3 (Jueves-Viernes): Formulario (6-8 horas)
   └─ Validar con prompt de FASE 3

SEMANA 2
└─ FASE 4 (Lunes-Martes): Validación y deployment (4-6 horas)
   └─ Validar con prompt de FASE 4 → ✅ HITO COMPLETADO
```

---

## 📌 NOTAS IMPORTANTES

1. **No construyas nada aún.** Este documento es solo el plan y los prompts de validación.

2. **Cuando valides cada fase,** usa el prompt proporcionado tal cual (o reformulado) para verificar el avance.

3. **Si algo no pasa la validación,** no sigas adelante. Corrige primero.

4. **Contexto de Brasaland:** Recuerda que es una cadena de restaurantes de 15 años, con presencia en Colombia y Florida. El tono debe ser profesional, establecido y moderno (digitalización de un negocio existente).

5. **Criterios de aceptación:** Son los que cuenta. Repasa la lista de FASE 4 regularmente.

6. **SEO y Accesibilidad:** No son opcionales. Brasaland necesita un sitio que rankee en Google y sea usable por todos.

---

## 📞 ESTRUCTURA DE CARPETAS FINAL ESPERADA

```
/workspaces/ai-engineering-company-project-monorepo_ARM/
├── website/
│   ├── index.html
│   ├── application.html
│   ├── validation.js
│   ├── styles.css (solo si es necesario)
│   └── README.md
│
├── milestones/
│   ├── Hito1.md (original)
│   ├── Hito1_pasos.md (este documento)
│   └── ...
│
├── BRIEFING.md
└── ...
```

---

**Este es tu mapa. ¡Ahora puedes comenzar!**
