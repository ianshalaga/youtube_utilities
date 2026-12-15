# Instrucciones para la interfaz web

Antes de crear o modificar componentes visuales, lee [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) y aplica sus tokens, reglas de contraste, semántica de color y convenciones Tailwind. Actualiza la hoja generada cuando cambie `static_src/css/main.css`.

## Versionado de recursos estáticos

- Después de modificar `static_src/css/main.css`, regenera `static/css/main.css` con `npm run css:build` desde `interfaces/web` e incrementa el parámetro `?v=N` de su referencia en `templates/base.html`.
- Después de modificar un recurso JavaScript o CSS bajo `static/`, incrementa el parámetro `?v=N` en todas las plantillas que lo referencian. Usa el mismo número nuevo en todas esas referencias para que el navegador solicite la versión actualizada.
