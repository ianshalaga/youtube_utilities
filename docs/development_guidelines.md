# Guía de desarrollo

Esta guía resume convenciones técnicas observadas en el código y pautas para extenderlo. El protocolo de trabajo para agentes está en `AGENTS.md`; la arquitectura y el mapa de carpetas se describen en `architecture.md` y `project_structure.md`.

## Antes de implementar

1. Localizar la interfaz que inicia el flujo y seguir las llamadas hasta la aplicación, servicios y dominio implicados.
2. Revisar componentes y pruebas existentes antes de añadir una nueva clase, módulo o dependencia.
3. Identificar quién coordina el caso de uso, quién ejecuta la capacidad técnica y dónde vive la regla de negocio.
4. Comprobar si hay efectos externos, persistencia o estado compartido y mantenerlos visibles en las dependencias.

## Responsabilidades

- **Dominio (`domain/`)**: representar conceptos, reglas y validaciones del problema, sin depender de frameworks o servicios externos.
- **Aplicaciones (`applications/`)**: coordinar los pasos de un caso de uso; varios flujos usan una clase `Processor` como punto principal.
- **Servicios (`services/`)**: implementar capacidades técnicas e integraciones, como acceso a APIs, persistencia, procesos externos y operaciones multimedia.
- **Composición (`composition/`)**: construir e inyectar dependencias compartidas cuando el proyecto tenga un factory para ese flujo.
- **Interfaces (`interfaces/`)**: traducir argumentos o solicitudes a llamadas de aplicación y presentar los resultados.
- **Core (`core/`)**: alojar capacidades transversales; evitar trasladar aquí lógica específica de una aplicación.

Estas responsabilidades describen la dirección deseada. Algunas aplicaciones auxiliares tienen estructuras propias; seguir el patrón local si el área no usa estas capas de forma completa.

## Añadir o modificar un flujo

1. Mantener los cambios acotados a los módulos necesarios.
2. Preferir las estructuras existentes bajo `applications/`, `domain/`, `services/`, `composition/` e `interfaces/` en lugar de crear directorios paralelos.
3. Inyectar dependencias por constructor o por la composición existente; evitar estado global implícito.
4. Mantener los detalles de SDKs, bases de datos, sistema de archivos y procesos externos en el límite que ya los gestiona.
5. Actualizar la interfaz correspondiente solo si el flujo debe exponerse desde CLI o web. La existencia de una carpeta de aplicación no la registra automáticamente.
6. Actualizar la documentación arquitectónica o de estructura si cambia una frontera, un punto de entrada o una convención compartida.

## Contratos de entrada y salida de aplicaciones

Las aplicaciones que se consumen desde más de una interfaz, o que se prevé exponer desde CLI y web, deben presentar un contrato estable independiente de esas interfaces:

- Definir una entrada tipada en `applications/<aplicacion>/input.py`, normalmente como `dataclass(frozen=True)`. Cada operación pública recibe su DTO como único argumento (por ejemplo, `process(input_data)`); si la aplicación expone operaciones distintas, puede definir un DTO por operación (por ejemplo, `load(load_input)` y `save(save_input)`) en lugar de agruparlas en una entrada artificial.
- Definir en `applications/<aplicacion>/output.py` el resultado tipado que devuelve el procesador cuando el caso de uso produce información útil para quien lo invoca. Para operaciones que solo comunican éxito o fallo, documentar ese contrato; los errores recuperables o fatales deben seguir una política explícita y no convertirse en diccionarios de presentación.
- Mantener ambos contratos en Python estándar: no incluir objetos `HttpRequest`, formularios de Django, widgets, objetos Rich, respuestas HTTP ni tipos de una biblioteca de interfaz.
- Hacer que cada adaptador traduzca su entrada a la entrada de aplicación. La CLI puede usar un builder; una vista web valida su formulario y crea el DTO antes de iniciar el trabajo. No pasar `cleaned_data` ni diccionarios genéricos hasta el procesador o el runner de aplicación.
- La interfaz presenta el resultado de aplicación en su propio formato. La web puede guardar o serializar una proyección del resultado para su registro de trabajos; esa proyección no sustituye al contrato de salida de la aplicación.
- Mantener el progreso de trabajos largos en un reporter o canal de eventos independiente. El resultado representa lo producido al terminar; los eventos representan el estado durante la ejecución.

La validación de formato y protocolo pertenece al adaptador (por ejemplo, campos requeridos o formato de una petición). Las precondiciones del caso de uso que deben cumplirse desde cualquier interfaz pertenecen a la aplicación o al dominio. Si una función es interna y de un solo uso, no necesita DTOs por formalidad; al convertirla en un caso de uso compartido, normalizar su contrato antes de añadir otro adaptador.

## Convenciones Python

- Usar `snake_case` para módulos, funciones y variables; `PascalCase` para clases.
- Preferir `pathlib.Path` para rutas, como en los procesadores e interfaces existentes.
- Añadir anotaciones de tipos a APIs públicas y conservar las firmas explícitas de los módulos cercanos.
- Usar nombres que indiquen la intención y la unidad o contexto cuando sea relevante; evitar abreviaturas ambiguas.
- Mantener funciones y clases con una responsabilidad identificable.
- Escribir docstrings para explicar contratos, precondiciones, efectos secundarios o decisiones que no sean evidentes. Evitar comentarios que repitan literalmente el código.
- Gestionar errores en la capa que puede decidir si continuar, reintentar, informar o detener el caso de uso; no ocultar excepciones genéricas.

## Integraciones y estado

- Encapsular llamadas a APIs externas en los módulos de servicio correspondientes; no propagar tipos del SDK a dominio o presentación.
- Reutilizar `services/system/process_runner.py` y los runners/proveedores multimedia existentes al invocar herramientas de sistema, cuando corresponda al flujo.
- Mantener separadas las persistencias que pertenecen a dominios o aplicaciones distintos. En particular, YouTube y ranking tienen módulos de almacenamiento separados.
- No asumir que los datos locales (`*.db`, tokens, manifiestos o configuración) pueden regenerarse o sobrescribirse; comprobar primero su uso.
- Para operaciones reanudables, persistir los estados mediante el repositorio del flujo y no introducir otro formato como fuente de verdad sin una decisión explícita.

## Pruebas y validación

Las pruebas usan pytest y están organizadas bajo `tests/` por dominio, servicios, aplicaciones, composición, interfaces e integración. `pytest.ini` define `integration` y `real_youtube` para pruebas que dependen de servicios externos.

- Añadir o ajustar pruebas en la carpeta correspondiente al comportamiento modificado.
- Probar reglas de dominio sin infraestructura cuando sea posible.
- Usar dobles de prueba para aislar APIs, procesos y persistencia en pruebas unitarias.
- Identificar las pruebas de integración que requieren credenciales, red o herramientas instaladas; no ejecutarlas como si fueran locales aisladas.
- Al informar resultados, especificar qué comandos se ejecutaron y qué dependencias o comprobaciones quedaron pendientes.

## Interfaz web

La web vive dentro de `interfaces/web/` y usa Django. Mantener vistas, formularios, URLs, templates y recursos estáticos dentro de la app web correspondiente. Si se cambia un flujo web, revisar también el registro en `config/urls.py` y `config/settings.py` cuando aplique.

El frontend usa fuentes en `static_src/` y artefactos servidos en `static/`; revisar los scripts de `package.json` antes de cambiar o regenerar recursos.

### Imágenes y formatos web

- Elegir el formato por tipo de recurso y compatibilidad: SVG para gráficos realmente vectoriales; WebP para raster estático con buena compresión y canal alfa; AVIF puede usarse cuando el ahorro justifique incluir un fallback.
- Para raster servido en el sitio, usar `<picture>` con WebP y una alternativa PNG/JPEG cuando el recurso o los navegadores objetivo requieran fallback.
- Para favicons, priorizar PNG transparente en tamaños adecuados y SVG solo si el archivo contiene trazados vectoriales reales. Mantener el formato de icono más compatible que requiera el producto; no depender de WebP para todos los navegadores o contextos de favicon.
- WebM (`video/webm`) es un formato contenedor de video, no un formato de imagen. No usarlo para logos, iconos ni favicons.
- Ajustar las dimensiones a su tamaño de presentación y densidad de pantalla, conservar transparencia cuando forme parte del diseño y comprobar el peso final del archivo.
- En imágenes de contenido, declarar `width` y `height`, usar texto alternativo adecuado y aplicar carga diferida solo a imágenes fuera de la primera vista.
- No guardar bajo extensión SVG una imagen raster embebida como si fuera vectorial. Evitar mantener en `static/` duplicados grandes que no se referencian desde templates, CSS o manifiestos.

## Dependencias

No añadir paquetes por conveniencia si la biblioteca estándar o una dependencia existente resuelve el problema. Antes de incorporar una dependencia, indicar el uso concreto y actualizar el manifiesto adecuado: `requirements.txt` para Python o `interfaces/web/package.json` para herramientas frontend.

