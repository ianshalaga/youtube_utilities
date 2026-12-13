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
| `brand-coral-soft` | `#FF8A83` | Texto coral en badges oscuros cuando se necesita más contraste. |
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

- Mantén la interfaz en tema oscuro y usa Outfit con la pila de fuentes del token `font-sans`.
- Los botones de ejecución comparten el formato neutral de las tarjetas de aplicación: contorno y texto lima, con relleno lima y texto carbón al interactuar. Sus iconos permanecen lima en ambos estados. Las acciones secundarias usan superficies carbón. Coral queda reservado para errores o acciones destructivas. Ocre se limita a avisos y detalles destacados.
- En el inicio, la cuadrícula usa `auto-fit`: calcula la anchura mínima a partir del nombre de aplicación más largo y ajusta automáticamente cuántas tarjetas entran por fila. Las tarjetas muestran el título centrado como botón delineado en lima; al pasar el cursor se rellenan de lima con texto carbón. La descripción se ofrece como ayuda contextual con borde y texto ocre.
- Los segmentos de ruta usan badges en forma de píldora, con fondos oscuros y tonos de marca para texto o borde. Mantén contraste suficiente en cada variante.
- Las ayudas contextuales de tarjetas y navegador comparten fondo carbón profundo, borde lima y texto lima. Los errores dinámicos conservan el mismo formato y cambian a coral según la semántica de estado.
- Agrupa el título, el campo, los controles adicionales y la ayuda de cada campo dentro de `.form-group`, con fondo de superficie, borde y separación interior.
- Mantén la línea inferior del encabezado en lima.
- Define estilos de componentes con utilidades Tailwind dentro de `@layer components` y `@apply` en `static_src/css/main.css`. No escribas reglas de presentación CSS aisladas en plantillas ni hojas estáticas por aplicación.
- Añade tokens globales nuevos al bloque `@theme` de `static_src/css/main.css`; evita repetir valores de color directamente en los componentes.
- Tras cambiar la fuente Tailwind, regenera `static/css/main.css` con `npm run css:build` desde `interfaces/web`.

## Iconografía

- No uses emojis en elementos de interfaz, etiquetas, botones, estados, navegación o mensajes de ayuda. Usa los símbolos del sprite compartido `static/icons/ui.svg` mediante `templates/shared/ui_icon.html` en plantillas y `window.UiIcons.create()` en JavaScript.
- Los iconos son SVG lineales de trazo uniforme, dibujados para representar la acción o el concepto (por ejemplo, una unión de medios, una colección, una exploración de carpeta o un estado). Elige el símbolo por su significado, no por una equivalencia literal con el emoji anterior.
- Los iconos de interfaz son decorativos cuando acompañan una etiqueta textual y deben llevar `aria-hidden="true"`; los controles solo con icono necesitan `aria-label` y `title`.
- Mantén el trazo con `currentColor` y el tamaño con las clases `.ui-icon`, `.ui-icon-sm`, `.ui-icon-lg` o `.ui-icon-status`. El color se asigna por función mediante las clases `.ui-icon-{nombre}`: lima para audio y acciones, ocre para vídeo y avisos, texto claro para iconos de imagen, coral para errores y gris para elementos neutros. Añade símbolos al sprite y conserva el `viewBox` de 24 × 24.
- El lenguaje visual toma como referencia los SVG de trazo coherente de [Lucide](https://lucide.dev/) y el formato de sprites SVG de [Tabler Icons](https://tabler.io/icons).

Ejemplo para un panel nuevo:

```css
@layer components {
  .mi-panel {
    @apply rounded-xl border border-brand-border bg-brand-surface p-5 text-brand-text;
  }
}
```
