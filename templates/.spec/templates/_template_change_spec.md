---
id: CHG-REQ-UI-[DOMINIO]-[NUM]
requirement: REQ-UI-[DOMINIO]-[NUM]
impact_type: "MINOR" # MAJOR | MINOR | PATCH
status: "Borrador" # Borrador | En Revision | Aprobado | Completado
date: YYYY-MM-DD
---

# CHG-REQ-UI-[DOMINIO]-[NUM]: [Título del Cambio]

## 1. Contexto y Objetivo / Diagnostico (/diagnose)
- **Problema o Necesidad UI:** Describe el defecto reproducido (si aplica `/diagnose` con causa raiz y test en rojo) o la capacidad funcional/visual solicitada.
- **Alcance y Restricciones:** Limites del cambio respecto a rutas, tokens semanticos, contratos HTTP/RFC 7807 y fronteras declaradas en `docs/backlog/pending.md`.

---

## 2. Impacto en Documentos Vivos (Delta)

| Documento Vivo | Tipo (`UF` / `Design` / `Technical`) | Accion (`Enriquecer` / `Crear` / `Sin impacto`) | Detalle del Delta |
| :--- | :--- | :--- | :--- |
| `docs/functional/user-flows/UF-[DOMINIO]-[NUM]-[slug].md` | `UF` | `Enriquecer` | Agregar o ajustar estados borde, invariantes FSM o reglas WCAG 2.1 AA |
| `docs/design/tokens-and-themes.md` | `Design` | `Sin impacto` | Consume tokens semanticos existentes (o detalla nuevos tokens claro/oscuro) |
| `docs/technical/component-hierarchy.md` | `Technical` | `Enriquecer` | Actualizar arbol de componentes, props/slots o `stateDiagram-v2` si aplica |

---

## 3. Diseno Tactico y Plan Paso a Paso

```mermaid
flowchart TD
    Diag["1. Diagnostico / Entrevista y Revision de Indices"] --> Spec["2. Enriquecer UF-* / Documentos Vivos"]
    Spec --> TestRed["3. Test Spec-First o Regresion en Rojo"]
    TestRed --> Impl["4. Implementacion Acotada a Fronteras"]
    Impl --> Verify["5. Verificacion Unit/a11y/E2E y Cierre Pre-Resolve"]
```

1. **Contratos, Esquemas y Mocks:** Ajustes previos en tipos, validaciones y handlers MSW.
2. **Componentes e Interaccion:** Cambios acotados a `[NEW]` / `[MODIFY]` / `[DELETE]` usando exclusivamente design tokens semanticos.
3. **Actualizacion de Documentos Vivos:** Confirmar o enriquecer los artefactos listados en la seccion 2 manteniendo `## Historial de Revisiones` <= 3 filas.

---

## 4. Plan de Pruebas y Riesgos
- **Pruebas Unitarias y Accesibilidad (`axe-core`):** Casos de exito, estados borde (`Loading`, `Empty`, `Error`), foco y teclado.
- **Pruebas E2E / Viewports (si aplica):** Verificacion en `390x844`, `768x1024`, `1280x800` y simetria claro/oscuro.
- **Riesgos y Mitigacion:** Posibles regresiones en componentes compartidos, degradacion de Web Vitals o incompatibilidad con contratos existentes.
