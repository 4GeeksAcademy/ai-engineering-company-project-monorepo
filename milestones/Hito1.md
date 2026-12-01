# RETO
Tu tarea es construir el primer punto de contacto digital de la empresa: un sitio web público profesional que presente lo que hacen y capture información de personas interesadas a través de un formulario de aplicación o registro.

Este sitio debe funcionar en cualquier dispositivo, cumplir con estándares de accesibilidad web, estar optimizado para motores de búsqueda, y presentar una experiencia de usuario pulida y profesional. No es solo "una página bonita" — es el primer paso hacia la modernización de una empresa que quiere seguir siendo relevante.

## INSTRUCCIONES DEL PM

Revisa el BRIEFING.md para entender exactamente qué hace nuestra empresa y qué información necesitamos capturar de las personas interesadas.

El sitio debe tener dos partes:

1. Landing page — Una página de presentación con:

Encabezado con navegación clara
Sección hero que explique qué hacemos y por qué nos deberían elegir
Sección destacando nuestras características principales o beneficios clave (basados en nuestra experiencia en el sector)
Información de contacto o llamado a la acción
Pie de página profesional
2. Formulario de aplicación/registro — Una página separada donde las personas puedan:

Completar sus datos personales
Proporcionar la información específica que necesitamos (ver BRIEFING.md)
Enviar su aplicación (no necesitas conectarlo a nada todavía, solo validar los datos)
Requisitos técnicos que debes cumplir:

Responsive: debe verse bien en móvil, tablet y escritorio
Accesible: usa HTML semántico, etiquetas ARIA cuando sea necesario, y atributos alt en imágenes
Optimizado para SEO: implementa Schema.org para marcar la información de la empresa
Validación completa del formulario con JavaScript — todos los campos deben validarse antes de "enviar"
Mensajes de error claros cuando algo no esté correcto
Usa Tailwind CSS para todo el diseño. No quiero ver CSS personalizado escrito a mano a menos que sea absolutamente necesario.

Hazlo profesional. Este es nuestro debut en el mundo digital y queremos causar una buena impresión.

## ESTRUCTURA

La estructura básica del proyecto debe tener la siguiente forma:

/
├── index.html (landing page)
├── application.html (formulario de aplicación/registro)
├── styles.css (solo si Tailwind CDN no es suficiente)
└── validation.js (lógica de validación del formulario)

### Puntos a tener en cuenta:
- Asegúrate de poder levantar el proyecto en el navegador durante el desarrollo usando un comando compatible con Codespaces desde la raíz del repositorio. 
Por ejemplo:    npx http-server . -p 3000 -a 0.0.0.0

- Comienza por la estructura HTML de la landing page, luego añade estilos con Tailwind, después trabaja en el formulario y finalmente implementa la validación.

## TAREAS del Reto

**Landing Page**
- [x] Crear index.html con estructura HTML5 semántica.
- [x] El proyecto puede ejecutarse localmente con un comando npm compatible con Codespaces.
- [x] Implementar un <header> con logotipo/nombre de la empresa y navegación.
- [x] Crear una sección Hero que presente la empresa y su propuesta de valor.
- [x] Añadir al menos dos secciones adicionales (características, beneficios, cómo funciona, experiencia, etc.).
- [x] Implementar un <footer> con información de contacto.
- [x] Incluir un enlace/botón que dirija al formulario de aplicación.
- [x] Aplicar estilos con Tailwind CSS usando clases utilitarias.
- [x] Hacer el diseño responsive con breakpoints para móvil, tablet y escritorio. (Revisado por el usuario en DevTools y navegador.)
- [x] Implementar diseño mobile-first.
- [x] Añadir etiquetas alt descriptivas a todas las imágenes.
- [x] Usar etiquetas HTML semánticas (<section>, <article>, <nav>, etc.).
- [x] Implementar atributos ARIA donde sea apropiado (aria-label, role).
- [x] Añadir marcado Schema.org para la información de la empresa (tipo Organization o LocalBusiness). (Validado por el usuario en validator.schema.org.)
- [x] Especificar un enlace URL pública de Codespaces (port forwarding → Public) para que se pueda visitar desde fuera. Validada desde otro dispositivo: https://sturdy-space-enigma-r4x664w7j97xcx9vj-3000.app.github.dev/

**Formulario de Aplicación/Registro**
- [ ] Crear application.html con un formulario estructurado.
- [ ] Incluir los campos especificados en tu BRIEFING.md.
- [ ] Usar tipos de input apropiados (email, tel, date, number, etc.).
- [ ] Añadir <label> asociado correctamente con cada input (usando el atributo for).
- [ ] Agrupar campos relacionados usando <fieldset> y <legend> donde sea apropiado.
- [ ] Marcar campos obligatorios con el atributo required.
- [ ] Implementar diseño responsive del formulario.
- [ ] Aplicar estilos de Tailwind para el formulario (espaciado, tamaños, estados de foco).
- [ ] Añadir botón de envío y botón secundario para limpiar el formulario.
- [ ] Crear validation.js para validar todos los campos del formulario.
- [ ] Implementar validación en tiempo real (mientras el usuario escribe o al perder el foco).
- [ ] Mostrar mensajes de error específicos para cada tipo de validación.
- [ ] Estilizar mensajes de error de forma clara y visible.
- [ ] Prevenir el envío del formulario si hay errores de validación.
- [ ] Mostrar un mensaje de éxito cuando la validación sea correcta (simular envío).

**IMPORTANTE:** Los nombres de campos, IDs de entidad y valores específicos del dominio en tu implementación deben coincidir con lo especificado en tu BRIEFING.md. Una implementación genérica que ignore el contexto no será aceptada.


## CRITERIOS DE ACEPTACION 

Los siguietes checkbox deben de cumplirse para dar el reto por construido y valido.

**Estructura y Semántica HTML**
- [x] El HTML usa etiquetas semánticas apropiadas en lugar de <div> genéricos.
- [x] Todas las imágenes tienen atributos alt descriptivos.
- [ ] Los formularios usan <label> correctamente asociados con inputs.
- [x] El marcado Schema.org está presente y correctamente implementado. (Validado por el usuario en validator.schema.org.)
- [x] La estructura del documento es lógica y jerárquica.

**Diseño Responsive y Tailwind**
- [x] El sitio es completamente responsive (se adapta a móvil, tablet y escritorio). (Revisado por el usuario en DevTools y navegador.)
- [x] Existe un comando documentado y funcional, compatible con Codespaces, para ejecutar el proyecto localmente con npx.
- [x] Se usa diseño mobile-first.
- [x] Todos los estilos usan clases utilitarias de Tailwind.
- [x] Los breakpoints de Tailwind (sm:, md:, lg:) se usan apropiadamente.
- [x] No hay CSS personalizado innecesario (solo Tailwind).
- [x] El diseño es visualmente coherente y profesional. (Revisado por el usuario.)
- [ ] El rendimiento se verifica con una puntuación mínima de 80 (ideal: por encima de 90) usando PageSpeed Insights en una URL pública de Codespaces (expón el puerto como Public). Si PageSpeed no puede alcanzar Codespaces, ejecuta Lighthouse desde las DevTools de Chrome (panel Lighthouse o extensión Lighthouse) contra la misma vista previa local de Codespaces e incluye esa captura.

**Accesibilidad**
- [x] Todos los elementos interactivos son accesibles por teclado.
- [x] Los atributos ARIA se usan donde mejoran la accesibilidad.
- [x] El contraste de colores cumple con estándares mínimos. (Revisado por el usuario.)
- [x] La navegación es lógica y predecible.
- [ ] Los mensajes de error son anunciados apropiadamente.

**Formulario y Validación**
- [ ] Todos los campos especificados en el BRIEFING.md están presentes.
- [ ] Los tipos de input son apropiados para cada campo.
- [ ] La validación con JavaScript funciona correctamente para todos los campos.
- [ ] Los mensajes de error son específicos y útiles (no solo «campo inválido»).
- [ ] La validación previene el envío de datos incorrectos.
- [ ] Los estados visuales del formulario son claros (foco, error, éxito).
- [ ] El botón de limpiar formulario funciona correctamente.

**Adherencia al Contexto**
- [x] La landing page refleja fielmente el tipo de empresa y sector especificado en BRIEFING.md.
- [x] El contenido es concreto, coherente y atractivo para el tipo de empresa.
- [ ] Los campos del formulario coinciden exactamente con los requeridos en BRIEFING.md.
- [ ] Cualquier regla de validación específica del dominio está implementada.
- [x] El tono y contenido son coherentes con una empresa establecida que se digitaliza.