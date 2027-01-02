"""Reordena por dentro un PDF para que el visor lo abra pidiendo pocos trozos. El contenido no cambia.

Uso: python3 herramientas/optimizar.py pdf/asignatura/archivo.pdf [...]
Comprueba que el texto y la imagen de cada página quedan igual; si no, deja el original.
"""
import os, sys
import pymupdf

def huella(d):
    return [(p.get_text(), p.get_pixmap(dpi=50).samples, len(p.get_links())) for p in d], d.get_toc()

for f in sys.argv[1:]:
    d = pymupdf.open(f)
    antes = huella(d)
    d.save(f + '.tmp', garbage=3, deflate=True, use_objstms=1)
    if huella(pymupdf.open(f + '.tmp')) != antes:
        os.remove(f + '.tmp'); print('distinto, no se cambia:', f); continue
    print(f, os.path.getsize(f), '->', os.path.getsize(f + '.tmp'))
    os.replace(f + '.tmp', f)
