# Apuntes del Máster en Ingeniería Industrial

Apuntes ordenados por año, cuatrimestre y asignatura. Página hecha por un alumno, sin ánimo de lucro. No es una web oficial de la UC3M.

- `apuntes.json`: lista de asignaturas y documentos.
- `asignaturas/<id>.json`: profesorado, temas, exámenes y evaluación.
- `pdf/<id>/`: los PDF, siempre con el mismo nombre de archivo.

Campos opcionales de un documento: `solucion` (ruta del PDF resuelto, lo pone en la pestaña Practicar) y `extra: true` (lo manda a «Más material»). En `asignaturas/<id>.json`, `empieza` es la lista de PDF de «Empieza por aquí». En `apuntes.json`, `examen: "AAAA-MM-DD"` en una asignatura pone la fecha del examen para todos; `examenHora` y `examenAulas` son opcionales.
