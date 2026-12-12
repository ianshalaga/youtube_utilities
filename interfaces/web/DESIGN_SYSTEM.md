# Sistema visual de la interfaz web

Este documento define las reglas de identidad visual para las páginas y componentes de `interfaces/web`. Debe consultarse antes de añadir o rediseñar elementos de la interfaz.

## Paleta de marca

| Token Tailwind | Color | Uso |
| --- | --- | --- |
| `brand-charcoal` | `#353437` | Fondo principal. |
| `brand-surface` | `#414043` | Paneles y superficies. |
| `brand-surface-raised` | `#4B494D` | Controles y superficies elevadas. |
| `brand-charcoal-deep` | `#29282B` | Fondos oscuros de botones, estados y entradas. |
| `brand-lime` | `#A3E635` | Acción principal, enlaces, foco, actividad y éxito. |
| `brand-coral` | `#EC544B` | Errores y acciones destructivas. |
| `brand-ochre` | `#CF8A31` | Advertencias y destacados puntuales. |
| `brand-text` | `#F4F3F0` | Texto principal y mensajes de error o advertencia. |
| `brand-muted` | `#BBB9BC` | Texto secundario y ayudas. |
| `brand-border` | `#99979B` | Límites de controles y superficies que necesiten separación visible. |

La escala aproxima la distribución visual **65 % carbón, 20 % lima, 10 % coral y 5 % ocre**. Son proporciones orientativas: el carbón debe dominar y los tres acentos deben conservar funciones distintas.

Las variantes interactivas y de estado están definidas junto a estos tokens en `static_src/css/main.css`: por ejemplo `brand-lime-hover`, `brand-coral-deep` y `brand-ochre-deep`. Usa esos tokens en lugar de introducir colores hexadecimales nuevos en los componentes.

## Contraste y significado

- El texto normal debe alcanzar como mínimo **4,5:1**; el texto grande, **3:1**. Los límites e indicadores visuales esenciales deben alcanzar **3:1** respecto a los colores adyacentes.
- La referencia de contraste sobre `brand-charcoal` es: lima **8,20:1**, coral **3,50:1** y ocre **4,32:1**. El lima funciona para texto y acciones sobre carbón. El coral y el ocre no deben usarse como texto pequeño sobre fondos oscuros.
- Para errores y advertencias, usa texto `brand-text`; reserva coral u ocre para el borde, el icono o el indicador. Acompaña siempre el color con una etiqueta o un icono que explique el estado.
- Sobre un botón `brand-lime`, usa texto oscuro (`brand-charcoal-deep`) para conservar el contraste.
- Usa `brand-muted` para texto secundario. No rebajes la opacidad del texto hasta que pierda contraste.

## Componentes y tipografía

- Mantén la interfaz en tema oscuro y usa Inter con la pila de fuentes del token `font-sans`.
- Las acciones principales usan lima; las acciones secundarias usan superficies carbón. Coral queda reservado para errores o acciones destructivas. Ocre se limita a avisos y detalles destacados.
- En el inicio, las aplicaciones se distribuyen en cuatro columnas en escritorio. Las tarjetas usan el fondo general, centran el título y colorean su inicial en lima; la descripción se ofrece como ayuda contextual.
- Define estilos de componentes con utilidades Tailwind dentro de `@layer components` y `@apply` en `static_src/css/main.css`. No escribas reglas de presentación CSS aisladas en plantillas ni hojas estáticas por aplicación.
- Añade tokens globales nuevos al bloque `@theme` de `static_src/css/main.css`; evita repetir valores de color directamente en los componentes.
- Tras cambiar la fuente Tailwind, regenera `static/css/main.css` con `npm run css:build` desde `interfaces/web`.

Ejemplo para un panel nuevo:

```css
@layer components {
  .mi-panel {
    @apply rounded-xl border border-brand-border bg-brand-surface p-5 text-brand-text;
  }
}
```
