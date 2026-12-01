# Carpeta `docs`

Esta carpeta contiene la **documentación transversal** del monorepo: guías de arquitectura, decisiones técnicas, convenciones, procesos, y cualquier material compartido entre aplicaciones, pipelines, agentes y workflows.

- **Propósito principal**: tener un punto único para la documentación “global” del proyecto (no específica de una sola app/agente).
- **Recomendación**: organiza la documentación por temas (arquitectura, despliegue, datos, seguridad, observabilidad, etc.) y mantén enlaces desde los READMEs de cada componente hacia estas guías.

## Ejecutar el sitio web localmente en Codespaces

Desde la raíz del repositorio, inicia el servidor con:

```bash
npx http-server . -p 3000 -a 0.0.0.0
```

En Codespaces, abre o reenvía el puerto `3000` para acceder al sitio en el navegador.
