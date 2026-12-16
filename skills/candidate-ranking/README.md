# Skill: ranking explicable de candidatos

## Propósito

Esta skill ayuda a Nexova a comparar candidatos contra criterios laborales definidos y genera rankings trazables para revisión humana.

## Alcance

- Aplicación: Operaciones de Selección.
- Responsable de negocio: Javier Almeida.
- Relación con el proyecto: soporte al pipeline de selección descrito en `memory-bank/progress.md`.
- Restricción principal: no sustituye la decisión humana ni usa atributos sensibles.

## Cómo usarla

1. Preparar una oferta estructurada en `job_profile`.
2. Preparar perfiles minimizados en `candidate_profiles`.
3. Definir pesos y reglas explícitas en `ranking_criteria`.
4. Indicar los campos excluidos en `sensitive_fields_policy`.
5. Ejecutar la skill con las entradas documentadas en `SKILL.md`.
6. Revisar evidencia, brechas y nivel de confianza antes de continuar.

## Resultado esperado

Un ranking ordenado con puntuación, razones, ventajas, brechas, evidencias, datos faltantes y marcado obligatorio de revisión humana.

## Validación

Validar la skill con al menos:

- Una entrada válida con candidatos completos.
- Una entrada incompleta que deba ser rechazada.
- Candidatos con datos sensibles o protegidos que deban excluirse.
- Candidatos empatados con criterios equivalentes.
- Evidencia suficiente frente a evidencia ausente.

Los criterios formales están definidos en `SKILL.md` bajo **Criterios de aceptación**.
