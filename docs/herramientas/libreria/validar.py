"""Valida y revisa archivos .drawio generados.

Uso:
    python validar.py                      # todos los .drawio bajo la carpeta actual
    python validar.py a.drawio carpeta/    # archivos o carpetas concretas
    python validar.py --estricto ...       # los AVISO también hacen fallar (código 1)

Errores (FALLO): XML mal formado o comprimido, ids duplicados, aristas rotas, padres inexistentes, tamaños no positivos.
Avisos (AVISO): problemas geométricos que se ven mal aunque el XML sea válido y que hay que corregir antes de entregar:
  - formas que se solapan sin estar una dentro de otra
  - etiquetas de arista que no caben o que pisan una forma, un texto u otra etiqueta
  - líneas casi horizontales o casi verticales que salen torcidas (anclas a distinta altura)
  - líneas que atraviesan una forma sólida (clase, componente, nodo) o la pestaña/título de un paquete
  - multiplicidades que tocan una forma o una línea
  - líneas o formas que pisan el texto de una decisión, de un actor o el título del límite del sistema
  - líneas que se salen del carril o del lienzo; formas idénticas una encima de otra
  - texto que no cabe en una acción, un estado o un óvalo (caso de uso)
  - diagramas tan alargados que el texto saldrá diminuto al exportar
"""

import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio import _en_elipse, caja_etiqueta, caja_titulo  # noqa: E402

PX_CHAR = 6.2  # ancho medio por carácter a 11 px (etiquetas: estimación conservadora)
PX_AJUSTE = 5.4  # ídem al ajustar texto a una caja; mismo valor que en drawio.py
PX_REAL = 4.9  # ancho medio real por carácter a 11 px: draw.io parte las líneas de un óvalo con este, no con el conservador


def _estilo(c) -> dict[str, str]:
    return dict(p.split("=", 1) for p in (c.get("style") or "").split(";") if "=" in p)


def _plano(valor: str) -> str:
    return re.sub(r"<[^>]+>", "\n", valor or "")


def _ancho(valor: str, tam: float = 11.0) -> float:
    return max((len(x) for x in _plano(valor).split("\n")), default=0) * PX_CHAR * tam / 11


def _rect(c):
    g = c.find("mxGeometry")
    return (float(g.get("x", 0)), float(g.get("y", 0)), float(g.get("width", 0)), float(g.get("height", 0)))


def _choca(a, b, tol=2.0):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax + tol < bx + bw and bx + tol < ax + aw and ay + tol < by + bh and by + tol < ay + ah


def _dentro(a, b, tol=2.0):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax >= bx - tol and ay >= by - tol and ax + aw <= bx + bw + tol and ay + ah <= by + bh + tol


def _segmento_atraviesa(p, q, r, margen=3.0) -> bool:
    """¿El segmento p-q atraviesa el interior del rectángulo r (encogido `margen` px)? Liang-Barsky."""
    x, y, w, h = r
    xmin, xmax, ymin, ymax = x + margen, x + w - margen, y + margen, y + h - margen
    if xmin >= xmax or ymin >= ymax:
        return False
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, p[0] - xmin), (dx, xmax - p[0]), (-dy, p[1] - ymin), (dy, ymax - p[1])):
        if pk == 0:
            if qk < 0:
                return False
        else:
            r_ = qk / pk
            if pk < 0:
                if r_ > t1:
                    return False
                t0 = max(t0, r_)
            else:
                if r_ < t0:
                    return False
                t1 = min(t1, r_)
    return t0 < t1


def revisar(ruta: Path) -> tuple[list[str], list[str]]:
    errores: list[str] = []
    avisos: list[str] = []
    try:
        arbol = ET.parse(ruta)
    except ET.ParseError as exc:
        return [f"XML mal formado: {exc}"], []

    raiz = arbol.getroot()
    if raiz.tag == "mxGraphModel":
        modelos = [(ruta.stem, raiz)]
    elif raiz.tag == "mxfile":
        modelos = []
        diagramas = raiz.findall("diagram")
        if not diagramas:
            errores.append("no hay ningún <diagram>")
        for dia in diagramas:
            modelo = dia.find("mxGraphModel")
            if modelo is None:
                errores.append(f"diagrama '{dia.get('name')}' comprimido o vacío: guarda sin comprimir")
            else:
                modelos.append((dia.get("name"), modelo))
    else:
        return [f"la raíz es <{raiz.tag}>, se esperaba <mxfile> o <mxGraphModel>"], []

    for _nombre, modelo in modelos:
        celdas = modelo.findall(".//mxCell")
        vistos: set[str] = set()
        for c in celdas:
            ident = c.get("id")
            if ident in vistos:
                errores.append(f"id duplicado: {ident}")
            vistos.add(ident)
        aristas = {c.get("id") for c in celdas if c.get("edge") == "1"}
        for c in celdas:
            ident = c.get("id")
            if c.get("parent") not in vistos and ident != "0":
                errores.append(f"{ident}: el padre '{c.get('parent')}' no existe")
            if c.get("edge") == "1":
                geo = c.find("mxGeometry")
                puntos = {p.get("as") for p in geo.findall("mxPoint")} if geo is not None else set()
                for extremo, punto in (("source", "sourcePoint"), ("target", "targetPoint")):
                    ref = c.get(extremo)
                    if ref and ref not in vistos:
                        errores.append(f"{ident}: {extremo}='{ref}' no existe")
                    if not ref and punto not in puntos:
                        errores.append(f"{ident}: arista sin {extremo} ni {punto}")
            if c.get("vertex") == "1":
                geo = c.find("mxGeometry")
                if geo is None:
                    errores.append(f"{ident}: vértice sin geometría")
                elif c.get("parent") in aristas:
                    pass
                elif float(geo.get("width", 0)) <= 0 or float(geo.get("height", 0)) <= 0:
                    errores.append(f"{ident}: ancho o alto no positivo")
        if not errores:
            avisos += _geometria(celdas, float(modelo.get("pageWidth", 1e9)), float(modelo.get("pageHeight", 1e9)))
            avisos += _texto_cabe(celdas)
    return errores, avisos


def _punto_en(ruta, fraccion):
    """Punto a `fraccion` (0..1) de la longitud de una polilínea y índice del tramo donde cae."""
    largos = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(ruta, ruta[1:])]
    objetivo, acumulado = sum(largos) * fraccion, 0.0
    for i, (largo, a, b) in enumerate(zip(largos, ruta, ruta[1:])):
        if acumulado + largo >= objetivo and largo > 0:
            f = (objetivo - acumulado) / largo
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), i
        acumulado += largo
    return ruta[-1], max(len(ruta) - 2, 0)


def _ruta_z(est, p0, p1):
    """Puntos intermedios del codo en Z que draw.io traza entre dos puertos enfrentados (sale por un lado y llega por
    el opuesto) a mitad de camino; None si los puertos no se enfrentan y la ruta no se puede predecir."""
    def lado(kx, ky):
        x, y = est.get(kx), est.get(ky)
        if x in ("0", "1") and y not in ("0", "1"):
            return "izq" if x == "0" else "der"
        if y in ("0", "1") and x not in ("0", "1"):
            return "arr" if y == "0" else "aba"
        return None
    sale, entra = lado("exitX", "exitY"), lado("entryX", "entryY")
    if (sale, entra) in (("aba", "arr"), ("arr", "aba")) and (p1[1] > p0[1]) == (sale == "aba"):
        ym = (p0[1] + p1[1]) / 2
        return [(p0[0], ym), (p1[0], ym)]
    if (sale, entra) in (("der", "izq"), ("izq", "der")) and (p1[0] > p0[0]) == (sale == "der"):
        xm = (p0[0] + p1[0]) / 2
        return [(xm, p0[1]), (xm, p1[1])]
    return None


def _elipse_choca(r, caja) -> bool:
    """¿La elipse inscrita en el rectángulo r toca la caja? (punto de la caja más cercano al centro)."""
    x, y, w, h = r
    cx, cy = x + w / 2, y + h / 2
    px = min(max(cx, caja[0]), caja[0] + caja[2])
    py = min(max(cy, caja[1]), caja[1] + caja[3])
    return ((px - cx) / (w / 2)) ** 2 + ((py - cy) / (h / 2)) ** 2 < 1


def _comparten(tramos_a, tramos_b, minimo: float = 12.0) -> bool:
    """True si algún tramo recto de una línea recorre más de `minimo` px del mismo eje que un tramo de la otra."""
    for p, q in tramos_a:
        for r, s in tramos_b:
            if abs(p[1] - q[1]) < 1 and abs(r[1] - s[1]) < 1 and abs(p[1] - r[1]) < 2:
                largo = min(max(p[0], q[0]), max(r[0], s[0])) - max(min(p[0], q[0]), min(r[0], s[0]))
            elif abs(p[0] - q[0]) < 1 and abs(r[0] - s[0]) < 1 and abs(p[0] - r[0]) < 2:
                largo = min(max(p[1], q[1]), max(r[1], s[1])) - max(min(p[1], q[1]), min(r[1], s[1]))
            else:
                continue
            if largo > minimo:
                return True
    return False


def _texto_cabe(celdas) -> list[str]:
    """Texto que no cabe en su compartimento: se ajusta al ancho (whiteSpace=wrap) y lo que sobra queda cortado."""
    avisos: list[str] = []
    for c in celdas:
        est = _estilo(c)
        if c.get("vertex") != "1" or "wrap" not in est.get("whiteSpace", ""):
            continue
        primero = (c.get("style") or "").split(";")[0]
        es_ovalo = primero == "ellipse"
        if est.get("overflow") != "hidden" and not (es_ovalo or primero == "rounded=1"):
            continue  # solo textos recortados, óvalos (casos de uso) y cajas redondeadas (acciones, estados)
        lineas_txt = [x for x in _plano(c.get("value")).split("\n") if x.strip()]
        geo = c.find("mxGeometry")
        if not lineas_txt or geo is None:
            continue
        w, h = float(geo.get("width", 0)), float(geo.get("height", 0))
        tam = float(est.get("fontSize", 11))
        if es_ovalo:
            # draw.io ajusta el texto al ancho de la caja, no al del contorno: las líneas de arriba y de abajo se salen
            # de la elipse si son largas. Se comprueba cada línea contra la cuerda de la elipse a su altura.
            lineas_o: list[str] = []
            for x in lineas_txt:
                actual = ""
                for palabra in x.split():
                    if actual and (len(actual) + 1 + len(palabra)) * PX_REAL * tam / 11 > w - 4:
                        lineas_o.append(actual)
                        actual = palabra
                    else:
                        actual = f"{actual} {palabra}".strip()
                lineas_o.append(actual)
            alto_t = len(lineas_o) * 16 * tam / 11
            for k, linea in enumerate(lineas_o):
                borde = abs((k + 0.5) * 16 * tam / 11 - alto_t / 2) + 8 * tam / 11  # distancia del centro al borde lejano de la línea
                cuerda = w * math.sqrt(max(0.0, 1 - (borde / (h / 2)) ** 2))
                if borde > h / 2 or len(linea) * PX_REAL * tam / 11 > cuerda + 2:
                    avisos.append(f"texto desbordado en '{c.get('id')}': '{linea}' no cabe en el contorno del óvalo; "
                                  "parte el texto con <br> o usa casos_uso.caso(), que lo hace solo")
                    break
            continue
        util = max(w - 10, 40)
        lineas = sum(max(1, math.ceil(len(x) * PX_AJUSTE * tam / 11 / util)) for x in lineas_txt)
        necesita = lineas * 16 * tam / 11
        if necesita > h + 2:
            avisos.append(f"texto cortado en '{c.get('id')}': necesita ~{necesita:.0f} px de alto y la forma mide {h:.0f}; "
                          "ensancha la clase o acorta el miembro")
    return avisos


def _geometria(celdas, ancho_pag: float = 1e9, alto_pag: float = 1e9) -> list[str]:
    avisos: list[str] = []
    aristas = {c.get("id") for c in celdas if c.get("edge") == "1"}
    vert = {c.get("id"): c for c in celdas if c.get("vertex") == "1"}
    top = {i: c for i, c in vert.items() if c.get("parent") not in aristas}  # todas las formas, también las anidadas

    def absoluto(c):
        x, y, w, h = _rect(c)
        padre = c.get("parent")
        while padre in vert:
            px, py, _, _ = _rect(vert[padre])
            x, y = x + px, y + py
            padre = vert[padre].get("parent")
        return (x, y, w, h)

    rect = {i: absoluto(c) for i, c in top.items()}
    ids = list(top)

    def estilo(i):
        return top[i].get("style") or ""

    def es_texto(i):
        e = estilo(i).split(";")[0]
        return e == "text" or e == "line" or "shape=umlFrame" in estilo(i)

    def es_vida(i):
        return "umlLifeline" in estilo(i) or "orthogonalPerimeter" in estilo(i)

    # 1. formas que se solapan sin contenerse (o idénticas, una encima de la otra)
    for n, a in enumerate(ids):
        if es_texto(a):
            continue
        for b in ids[n + 1:]:
            if es_texto(b):
                continue
            if _choca(rect[a], rect[b]) and not _dentro(rect[a], rect[b]) and not _dentro(rect[b], rect[a]):
                avisos.append(f"formas solapadas: '{a}' y '{b}'")
            elif _dentro(rect[a], rect[b], tol=1.0) and _dentro(rect[b], rect[a], tol=1.0) \
                    and top[a].get("parent") != b and top[b].get("parent") != a:
                avisos.append(f"formas idénticas una encima de la otra: '{a}' y '{b}'; mueve una")

    # Texto que cae fuera de su forma (pregunta de una decisión, nombre de un actor) y título del límite del sistema:
    # ninguna línea ni forma debe pisarlo
    textos: dict[str, tuple] = {}
    for i in ids:
        caja_t = caja_etiqueta(top[i].get("value"), top[i].get("style"), rect[i]) \
            or caja_titulo(top[i].get("value"), top[i].get("style"), rect[i])
        if caja_t:
            textos[i] = caja_t
    elipse = {i for i in ids if estilo(i).split(";")[0] == "ellipse" and (top[i].get("value") or "").strip()}

    # Contenedores transparentes (paquete, carril, sistema): una línea puede cruzarlos. Las clases y los nodos 3D son sólidos.
    def contiene_formas(a):
        return any(b != a and top[b].get("parent") in ("1", a) and not es_texto(b) and not es_vida(b) and _dentro(rect[b], rect[a])
                   and rect[a][2] * rect[a][3] > rect[b][2] * rect[b][3] for b in ids)

    transparentes = {a for a in ids if not es_texto(a) and "stackLayout" not in estilo(a)
                     and _estilo(top[a]).get("shape") != "cube" and contiene_formas(a)}
    candidatos = [k for k in ids if not es_texto(k) and not es_vida(k) and k not in transparentes
                  and (top[k].get("parent") == "1" or top[k].get("parent") in transparentes)]

    # formas que pisan el texto de otra: título del límite del sistema, nombre de un actor, pregunta de una decisión
    for k, caja_t in textos.items():
        for j in candidatos:
            if j != k and (_elipse_choca(rect[j], caja_t) if j in elipse else _choca(rect[j], caja_t, tol=1.0)):
                avisos.append(f"la forma '{j}' pisa el texto de '{k}' (título o nombre): sepáralas")

    # 2. ruta de cada arista (None si draw.io la decide solo)
    rutas: dict[str, list] = {}
    info: dict[str, tuple] = {}
    for c in celdas:
        if c.get("edge") != "1":
            continue
        ident, o, d = c.get("id"), c.get("source"), c.get("target")
        est = _estilo(c)
        geo = c.find("mxGeometry")
        pts = {p.get("as"): (float(p.get("x")), float(p.get("y"))) for p in geo.findall("mxPoint")}
        arr = geo.find("Array")
        waypoints = [(float(w.get("x")), float(w.get("y"))) for w in arr.findall("mxPoint")] if arr is not None else []
        ruta = None
        if not o and not d and "sourcePoint" in pts and "targetPoint" in pts:
            ruta = [pts["sourcePoint"], *waypoints, pts["targetPoint"]]
        elif o in rect and d in rect:
            def ancla(i, kx, ky, hacia):
                x, y, w, h = rect[i]
                if kx in est and ky in est:
                    return (x + float(est[kx]) * w, y + float(est[ky]) * h)
                cx, cy = x + w / 2, y + h / 2
                dx, dy = hacia[0] - cx, hacia[1] - cy
                if not dx and not dy:
                    return (cx, cy)
                k = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
                return (cx + dx * k, cy + dy * k)
            co = (rect[o][0] + rect[o][2] / 2, rect[o][1] + rect[o][3] / 2)
            cd = (rect[d][0] + rect[d][2] / 2, rect[d][1] + rect[d][3] / 2)
            p0 = ancla(o, "exitX", "exitY", waypoints[0] if waypoints else cd)
            p1 = ancla(d, "entryX", "entryY", waypoints[-1] if waypoints else co)
            tiene_anclas = "exitX" in est and "entryX" in est
            if tiene_anclas and not waypoints:
                dx, dy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
                limite, razon = (40, 2) if est.get("edgeStyle") == "orthogonalEdgeStyle" else (12, 4)  # una recta oblicua es normal
                if 0.5 < dy <= limite and dx >= razon * dy or 0.5 < dx <= limite and dy >= razon * dx:
                    avisos.append(f"línea torcida '{ident}' ({o} -> {d}): anclas desalineadas (dx={dx:.0f}, dy={dy:.0f}); "
                                  "usa d.enlace_h / d.enlace_v o alinea las formas")
            ortogonal = est.get("edgeStyle") == "orthogonalEdgeStyle"
            alineada = abs(p0[0] - p1[0]) < 1 or abs(p0[1] - p1[1]) < 1
            if not ortogonal or waypoints or alineada:
                ruta = [p0, *waypoints, p1]
            else:
                z = _ruta_z(est, p0, p1) if tiene_anclas else None
                if z is not None:
                    ruta = [p0, *z, p1]
                else:
                    avisos.append(
                        f"ruta indeterminada '{ident}' ({o} -> {d}): es ortogonal y no lleva puertos alineados ni puntos, "
                        "así que draw.io la traza al abrir el archivo y puede cruzar formas o pisar textos sin que se vea "
                        "aquí; usa d.enlace_auto, d.enlace_h o d.enlace_v, o pasa salida, entrada y puntos")
        if ruta:
            if waypoints and est.get("edgeStyle") != "orthogonalEdgeStyle":
                for a, b in zip(ruta, ruta[1:]):  # un tramo casi recto pero no del todo se ve como un error de dibujo
                    dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
                    if 0.5 < dy <= 12 and dx >= 2 * dy or 0.5 < dx <= 12 and dy >= 2 * dx:
                        avisos.append(f"línea torcida '{ident}': un tramo de {dx:.0f} x {dy:.0f} px debería ser recto; "
                                      "haz coincidir el punto intermedio con el ancla (usa d.geo para calcularlo)")
                        break
            rutas[ident] = ruta
            info[ident] = (c, o, d, est)

    def tramos(ruta, ortogonal):
        """Tramos analizables: en estilo ortogonal solo los alineados con un eje (draw.io inventa los codos)."""
        for a, b in zip(ruta, ruta[1:]):
            if not ortogonal or abs(a[0] - b[0]) < 1 or abs(a[1] - b[1]) < 1:
                yield a, b

    # 3. líneas que atraviesan formas sólidas o la pestaña/título de un paquete
    for ident, ruta in rutas.items():
        _, o, d, est = info[ident]
        orto = est.get("edgeStyle") == "orthogonalEdgeStyle"
        segs = list(tramos(ruta, orto))
        for k in candidatos:
            if k in (o, d) or (o in rect and _dentro(rect[o], rect[k])) or (d in rect and _dentro(rect[d], rect[k])):
                continue
            if any(_en_elipse(a, b, rect[k]) if k in elipse else _segmento_atraviesa(a, b, rect[k]) for a, b in segs):
                avisos.append(f"la línea '{ident}' ({o or 'punto'} -> {d or 'punto'}) atraviesa la forma '{k}'")
        for k, caja_t in textos.items():
            if any(_segmento_atraviesa(a, b, caja_t, margen=0.5) for a, b in segs):
                avisos.append(f"la línea '{ident}' pasa por el texto de '{k}' (decisión, actor o título): "
                              "cambia el puerto de la línea o mueve la forma")
        pagina = [p for p in ruta[1:-1] if not (0 <= p[0] <= ancho_pag and 0 <= p[1] <= alto_pag)]
        if pagina:
            avisos.append(f"la línea '{ident}' se sale del lienzo (por ({pagina[0][0]:.0f}, {pagina[0][1]:.0f})): "
                          "ensancha el diagrama o mueve las formas para dejar pasillo")
        elif o in top and d in top and top[o].get("parent") == top[d].get("parent") != "1" and top[o].get("parent") in rect:
            cx, cy, cw, ch = rect[top[o].get("parent")]
            fuera = [p for p in ruta[1:-1] if not (cx <= p[0] <= cx + cw and cy <= p[1] <= cy + ch)]
            if fuera:
                avisos.append(f"la línea '{ident}' se sale del carril o contenedor '{top[o].get('parent')}': "
                              "deja más margen entre las formas y el borde")
        for k in ids:
            st = _estilo(top[k])
            if st.get("shape") != "folder" or k in (o, d):
                continue
            x, y, w, _ = rect[k]
            tab_w = max(float(st.get("tabWidth", 60)), _ancho(top[k].get("value"), 12) * 1.1 + 16)
            tab_x = x + w - tab_w if st.get("tabPosition") == "right" else x
            tab = (tab_x, y, tab_w, float(st.get("tabHeight", 24)))
            if any(_segmento_atraviesa(a, b, tab, margen=1.0) for a, b in segs):
                avisos.append(f"la línea '{ident}' cruza la pestaña o el título del paquete '{k}': "
                              "mueve la forma de destino o el paquete para que la línea no pase bajo el título")

    # 3b. líneas que se montan una sobre otra: el ojo no distingue a cuál pertenece cada tramo
    lista = [(i, list(tramos(r, info[i][3].get("edgeStyle") == "orthogonalEdgeStyle"))) for i, r in rutas.items()]
    for n, (i, si) in enumerate(lista):
        for j, sj in lista[n + 1:]:
            entrada_i = (_estilo(info[i][0]).get("entryX"), _estilo(info[i][0]).get("entryY"))
            entrada_j = (_estilo(info[j][0]).get("entryX"), _estilo(info[j][0]).get("entryY"))
            if info[i][2] and info[i][2] == info[j][2] and entrada_i == entrada_j and entrada_i != (None, None):
                continue  # confluencia: dos líneas que llegan al mismo punto de entrada de la misma forma
            if _comparten(si, sj):
                avisos.append(f"las líneas '{i}' y '{j}' van superpuestas en un tramo: usa puertos o puntos distintos")

    # 4. etiquetas de línea (nombre, evento, protocolo)
    cajas_etiqueta: list[tuple[str, tuple]] = []
    for ident, ruta in rutas.items():
        c, o, d, est = info[ident]
        valor = c.get("value") or ""
        if not valor.strip():
            continue
        try:
            tam = float(est.get("fontSize", 11))
        except ValueError:
            tam = 11.0
        ancho = _ancho(valor, tam)
        alto_et = 16 * max(1, len(_plano(valor).strip().split("\n")))
        x_geo = float(c.find("mxGeometry").get("x", 0))  # posición -1..1 de la etiqueta a lo largo de la línea
        (mx, my), idx = _punto_en(ruta, (x_geo + 1) / 2)
        caja = (mx - ancho / 2, my - alto_et - 2, ancho, alto_et) if est.get("verticalAlign") == "bottom" \
            else (mx - ancho / 2, my - alto_et / 2, ancho, alto_et)
        a, b = ruta[idx], ruta[idx + 1]
        if o in rect and d in rect and abs(b[0] - a[0]) >= abs(b[1] - a[1]) and ancho > abs(b[0] - a[0]) - 6:
            avisos.append(f"etiqueta '{_plano(valor).strip()}' de '{ident}' (~{ancho:.0f} px) no cabe en el tramo de "
                          f"{abs(b[0] - a[0]):.0f} px: separa más las formas (drawio.hueco_para) o acórtala")
        for k in candidatos:
            if (o in rect and _dentro(rect[o], rect[k])) or (d in rect and _dentro(rect[d], rect[k])):
                continue  # contenedor (carril, paquete, nodo) que ya incluye a una de las formas unidas
            if _choca(caja, rect[k], tol=1.0) and not _dentro(rect[k], caja):
                avisos.append(f"la etiqueta '{_plano(valor).strip()}' de '{ident}' pisa la forma '{k}'")
        for k, caja_t in textos.items():
            if _choca(caja, caja_t, tol=1.0):
                avisos.append(f"la etiqueta '{_plano(valor).strip()}' de '{ident}' pisa el texto de '{k}'")
        for otra, ruta_o in rutas.items():  # una línea ajena que pasa por el texto de la etiqueta
            orto_o = info[otra][3].get("edgeStyle") == "orthogonalEdgeStyle"
            if otra == ident or _comparten(list(tramos(ruta, info[ident][3].get("edgeStyle") == "orthogonalEdgeStyle")),
                                           list(tramos(ruta_o, orto_o))):
                continue  # las que van superpuestas ya se avisan como tales
            if any(_segmento_atraviesa(p, q, caja, margen=0.5) for p, q in tramos(ruta_o, orto_o)):
                avisos.append(f"la etiqueta '{_plano(valor).strip()}' de '{ident}' queda sobre la línea '{otra}': "
                              "mueve la forma o la etiqueta para que ninguna línea pase por su texto")
        propios = [(p, q) for j, (p, q) in enumerate(zip(ruta, ruta[1:])) if j != idx]
        if any(_segmento_atraviesa(p, q, caja, margen=0.5) for p, q in propios):
            avisos.append(f"la etiqueta '{_plano(valor).strip()}' de '{ident}' se monta sobre otro tramo de su misma línea "
                          "(codo muy cerca): acórtala, pártela con <br> o mueve el codo")
        cajas_etiqueta.append((ident, caja))
    for n, (a, ra) in enumerate(cajas_etiqueta):
        for b, rb in cajas_etiqueta[n + 1:]:
            if _choca(ra, rb, tol=1.0):
                avisos.append(f"etiquetas que se pisan: '{a}' y '{b}'")

    # 5. etiquetas de extremo (multiplicidades): no deben tocar ninguna forma ni ninguna línea
    for ident, c in vert.items():
        arista = c.get("parent")
        if arista not in rutas or not (c.get("value") or "").strip():
            continue
        g = c.find("mxGeometry")
        off = g.find("mxPoint")
        dx, dy = (float(off.get("x")), float(off.get("y"))) if off is not None else (0.0, 0.0)
        (px, py), _ = _punto_en(rutas[arista], (float(g.get("x", 0)) + 1) / 2)
        ancho = _ancho(c.get("value")) + 4
        caja = (px + dx - ancho / 2, py + dy - 8, ancho, 16)
        nombre = _plano(c.get("value")).strip()
        for k in candidatos:
            if _choca(caja, rect[k], tol=0.5):
                avisos.append(f"la multiplicidad '{nombre}' de '{arista}' pisa la forma '{k}'")
        for otra, ruta in rutas.items():
            orto = info[otra][3].get("edgeStyle") == "orthogonalEdgeStyle"
            if any(_segmento_atraviesa(p, q, caja, margen=0.5) for p, q in tramos(ruta, orto)):
                avisos.append(f"la multiplicidad '{nombre}' de '{arista}' queda sobre la línea '{otra}'")

    # 6. proporción: un diagrama muy alargado se exporta con el texto diminuto
    formas = [rect[k] for k in ids if top[k].get("parent") == "1" and not es_vida(k)]
    if formas:
        ancho_total = max(x + w for x, _, w, _ in formas) - min(x for x, _, _, _ in formas)
        alto_total = max(y + h for _, y, _, h in formas) - min(y for _, y, _, _ in formas)
        largo, corto = max(ancho_total, alto_total), max(min(ancho_total, alto_total), 1)
        if largo > 1500 and largo / corto > 3:
            avisos.append(f"proporción muy alargada ({ancho_total:.0f} x {alto_total:.0f} px): al exportar el texto sale "
                          "diminuto; reparte las formas en varias filas")
    return avisos


def recoger(args: list[str]) -> list[Path]:
    destinos = [Path(a) for a in args] or [Path.cwd()]
    archivos: list[Path] = []
    for destino in destinos:
        if destino.is_dir():
            archivos += sorted(destino.rglob("*.drawio"))
        elif destino.suffix == ".drawio":
            archivos.append(destino)
    return archivos


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):  # tildes bien aunque la salida vaya por tubería (Windows usa cp1252)
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    argv = [a for a in sys.argv[1:] if not a.startswith("--")]
    estricto = "--estricto" in sys.argv
    archivos = recoger(argv)
    if not archivos:
        print("No se encontró ningún .drawio.")
        return 1
    fallos = con_avisos = 0
    for ruta in archivos:
        errores, avisos = revisar(ruta)
        if errores:
            fallos += 1
            print(f"FALLO {ruta}")
            for e in errores:
                print(f"   - {e}")
        elif avisos:
            con_avisos += 1
            print(f"AVISO {ruta}")
            for a in avisos:
                print(f"   - {a}")
        else:
            print(f"OK    {ruta}")
    print(f"\n{len(archivos) - fallos - con_avisos}/{len(archivos)} limpios, {con_avisos} con avisos, {fallos} con fallos")
    return 1 if fallos or (estricto and con_avisos) else 0


if __name__ == "__main__":
    sys.exit(main())
