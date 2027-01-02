# Apuntes del Máster en Ingeniería Industrial

Apuntes ordenados por año, cuatrimestre y asignatura. Página hecha por un alumno, sin ánimo de lucro. No es una web oficial de la UC3M.

- `apuntes.json`: lista de asignaturas y documentos.
- `asignaturas/<id>.json`: profesorado, temas, exámenes y evaluación.
- `pdf/<id>/`: los PDF, siempre con el mismo nombre de archivo.

Campos opcionales de un documento: `solucion` (ruta del PDF resuelto, lo pone en la pestaña Ejercicios) y `extra: true` (lo manda a «Más material»). En `asignaturas/<id>.json`, `guia` es la guía de estudio de «Empieza por aquí»: `pasos` (título, texto y `docs` con `archivo`, `texto` y `pagina`; `libera: true` si el parcial lo quita) y `quita` (qué quita el parcial, con su fuente; `casilla` añade la marca «He aprobado el parcial»). Con `justo` (consejo para quien va justo de tiempo) se crea además el PDF de una hoja `pdf/<id>/orden-de-estudio.pdf`: `node herramientas/orden.js`, cada vez que cambie la guía. Sin `guia`, `empieza` es la lista de PDF que sale ahí. En `apuntes.json`, `examen: "AAAA-MM-DD"` en una asignatura pone la fecha del examen para todos; `examenHora` y `examenAulas` son opcionales.

Aportaciones: un documento con `aportacion: true` sale en la pestaña Compañeros de su asignatura y, en Temas, dentro de su tema (si `tema` coincide con uno) y en el apartado «De compañeros». `autor` es opcional: solo si quien lo envió eligió salir con su nombre (la nota del envío empieza por «Publicar con el nombre: …»); sin él pone «De un compañero». Los enlaces aprobados van en `enlaces` (en `apuntes.json`), con `asignatura`, `titulo`, `url` y `nota` opcional, y salen en esa misma pestaña. Al buzón llegan como un aviso de texto cuyo título empieza por «ENLACE». `buzon` (en `apuntes.json`) es la dirección del script que recibe los envíos; vacía, los formularios no se ven. El código del script está en `buzon/codigo.gs`. En `asignaturas/<id>.json`, `aviso` es una nota destacada arriba de la ficha.

Tras añadir o cambiar un PDF, ejecuta `python3 herramientas/portadas.py` para crear la miniatura de su primera página en `portadas/`. Si el PDF trae problemas o cambia de páginas, añade sus líneas en `herramientas/problemas.py` y ejecútalo: crea `problemas.json`, el índice de la búsqueda por tipo de problema. Un enlace a una página concreta se escribe `#documento~página`.

Foro: `"foro": true` en `apuntes.json` enseña la pestaña Foro en cada asignatura. Los mensajes salen al momento y se guardan en la hoja de Google «Foro web MII», en la carpeta privada del buzón. Para quitar uno, borra su fila o escribe algo en su columna «oculto»; desde aquí se puede esconder poniendo su id en `foroOcultos`. Los límites y la lista de insultos están en `buzon/codigo.gs`. `herramientas/prueba-foro.js` prueba ese código sin tocar Google (`node herramientas/prueba-foro.js`). El tema de una duda va en la primera línea del mensaje, entre corchetes (`[Tema 1. …]`), y tiene que coincidir con un `nombre` de `temas`: si se cambia ese nombre, los mensajes antiguos enseñan los corchetes y no salen en el filtro. El aviso de mensajes nuevos se calcula en cada navegador.

Exámenes: un documento con `convocatoria` (texto que ordena la lista, como `2025-06`) sale en la pestaña Exámenes en vez de en Temas. `archivo` es el enunciado y `solucion` el PDF resuelto, que no hace falta dar de alta aparte (`paginasSolucion` es su número de páginas). `minutos` es la duración que da el enunciado; sin ella, el simulacro propone 2 horas. `nota` es una advertencia que se ve junto al examen.

Calendario: `calendario.json`. `entregas` es una lista de `{"asignatura": "<id>", "titulo": "…", "fecha": "AAAA-MM-DD", "hora": "23:59", "nota": "…"}` (hora y nota, si las hay; sin nombres de alumnos). `dificultad` da a cada tema un nivel de 1 (fácil) a 3 (difícil), en el orden en que se propone estudiarlos: es una estimación de quien hace la página, no un dato oficial; el `tema` debe ser igual al `nombre` del tema. `cortos` son los nombres breves del calendario. El plan de cada persona se calcula y se guarda en su navegador (`reparte()` en `index.html`).

«Me ha servido»: el total de cada documento lo guarda el script de `buzon/` en la hoja «Valoraciones web MII» y llega junto con los mensajes del foro (`votos`). Si el script publicado es anterior, los botones no salen. El problema del día sale de `problemas.json` (los que tienen enunciado sin resolver) y de los documentos con `solucion`. El cronómetro, las notas de los problemas y el plan no salen del navegador.

`calendario` y `problemaDia` en `apuntes.json` enseñan (`true`) o esconden (`false`) el calendario con su plan y el problema del día. Con el calendario apagado, el tiempo de estudio sale en el inicio. Lo que cada uno tuviera guardado no se pierde.

Visitas: `index.html` carga al final el contador de GoatCounter (sitio `cbmrm`). Para quitarlo, borra esa línea.

## Sin conexión

`sw.js` guarda la web y cada PDF que se abre para leerlos sin internet. Con internet todo se pide a la red, así que publicar cambios no necesita nada más.

## PDF que tardan en abrir

Después de añadir o rehacer un PDF grande: `python3 herramientas/optimizar.py pdf/asignatura/archivo.pdf`. Lo reordena por dentro sin cambiar el contenido, para que el visor lo abra pidiendo pocos trozos.
