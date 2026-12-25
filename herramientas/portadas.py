"""Crea portadas/<asignatura>/<archivo>.jpg con la primera página de cada PDF. Uso: python3 herramientas/portadas.py (necesita pymupdf)."""
import json, os, pymupdf
raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
docs = json.load(open(os.path.join(raiz, 'apuntes.json')))['documentos']
for a in {x for d in docs for x in (d['archivo'], d.get('solucion')) if x}:
    sal = os.path.join(raiz, 'portadas', a[4:-4] + '.jpg')
    ent = os.path.join(raiz, a)
    if os.path.exists(sal) and os.path.getmtime(sal) >= os.path.getmtime(ent): continue
    os.makedirs(os.path.dirname(sal), exist_ok=True)
    with pymupdf.open(ent) as doc:
        p = doc[0]; z = 208 / p.rect.width
        r = p.rect; r.y1 = min(r.y1, r.y0 + r.width * 1.42)  # páginas muy largas: solo la parte de arriba
        p.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=r, alpha=False).save(sal, jpg_quality=72)
