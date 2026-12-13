"""Ayudas para escribir archivos .drawio (XML sin comprimir) con formas UML."""

import html
import math
import re
from pathlib import Path

LINEA = 16  # alto de una línea de texto a fontSize 11


def esc(texto: str) -> str:
    return html.escape(texto, quote=True)


def ancho_texto(texto: str, tam: int = 11) -> int:
    """Ancho aproximado en px de una etiqueta (sin etiquetas HTML; la línea más larga). Estimación conservadora."""
    lineas = re.sub(r"<[^>]+>", "\n", texto).split("\n")
    return int(max((len(linea) for linea in lineas), default=0) * 6.2 * tam / 11)


PX_AJUSTE = 5.4  # ancho medio por carácter a 11 px al ajustar texto a una caja (medido en draw.io: 4,5-5,0; margen +10 %).
#                  Es el mismo valor que usa validar.py: si lo cambias, cámbialo allí.


PASILLO = 44  # separación de un rodeo respecto a las formas: más que el desplazamiento de las multiplicidades (24)


def caja_etiqueta(valor: str, estilo: str, caja):
    """Caja (x, y, w, h) que ocupa el texto de una forma cuando su estilo lo saca fuera de ella (labelPosition o
    verticalLabelPosition distintos del centro: decisiones, actores, eventos de tiempo); None si el texto va dentro.
    Es una estimación (PX_AJUSTE por carácter); validar.py usa la misma función."""
    est = dict(p.split("=", 1) for p in (estilo or "").split(";") if "=" in p)
    pos_h, pos_v = est.get("labelPosition", "center"), est.get("verticalLabelPosition", "middle")
    if pos_h == "center" and pos_v == "middle":
        return None
    lineas = [t for t in re.sub(r"<[^>]+>", "\n", valor or "").split("\n") if t.strip()]
    if not lineas:
        return None
    tam = float(est.get("fontSize", 11))
    ancho = max(len(t) for t in lineas) * PX_AJUSTE * tam / 11 + 6
    alto = len(lineas) * 16 * tam / 11
    x, y, w, h = caja
    x0 = x - ancho - 2 if pos_h == "left" else x + w + 2 if pos_h == "right" else x + w / 2 - ancho / 2
    y0 = y - alto if pos_v == "top" else y + h if pos_v == "bottom" else y + h / 2 - alto / 2
    return (x0, y0, ancho, alto)


def caja_titulo(valor: str, estilo: str, caja):
    """Caja del título de un contenedor con el texto arriba (el límite del sistema en casos de uso, por ejemplo):
    ninguna forma ni línea debe pasar por ella. None si no es un contenedor de ese tipo."""
    est = dict(p.split("=", 1) for p in (estilo or "").split(";") if "=" in p)
    if est.get("container") != "1" or est.get("verticalAlign") != "top" or est.get("shape") == "folder" \
            or not (valor or "").strip():
        return None
    tam = float(est.get("fontSize", 12))
    negrita = 1.1 if "fontStyle" in est and int(est["fontStyle"]) & 1 else 1.0
    ancho = len(re.sub(r"<[^>]+>", "", valor)) * PX_AJUSTE * tam / 11 * negrita + 8
    x, y, w, _ = caja
    return (x + w / 2 - ancho / 2, y + float(est.get("spacingTop", 0)), ancho, tam * 1.5)


def _en_elipse(p, q, caja, margen: float = 2.0) -> bool:
    """True si el segmento p-q entra en el interior de la elipse inscrita en la caja (encogida `margen` px)."""
    x, y, w, h = caja
    rx, ry = w / 2 - margen, h / 2 - margen
    if rx <= 0 or ry <= 0:
        return False
    cx, cy = x + w / 2, y + h / 2
    largo = math.hypot(q[0] - p[0], q[1] - p[1])
    pasos = max(2, int(largo / 3))
    for k in range(pasos + 1):
        t = k / pasos
        px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 < 1:
            return True
    return False


def _cruza(p, q, r, s) -> bool:
    """True si los segmentos p-q y r-s se cruzan de verdad (no solo se tocan en un extremo)."""
    def giro(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2, d3, d4 = giro(r, s, p), giro(r, s, q), giro(p, q, r), giro(p, q, s)
    return d1 * d2 < -1e-6 and d3 * d4 < -1e-6


def _roce(ruta, otra, comun_ini: bool = False, comun_fin: bool = False) -> float:
    """Penalización de una ruta respecto a otra ya trazada: tramos montados (la peor), casi paralelos y cruces.
    comun_ini / comun_fin: las dos parten de (o llegan a) el mismo punto, así que se juntan ahí a propósito."""
    pen = 0.0
    sa, sb = list(zip(ruta, ruta[1:])), list(zip(otra, otra[1:]))
    for i, (p, q) in enumerate(sa):
        for j, (r, s) in enumerate(sb):
            horiz = abs(p[1] - q[1]) < 1 and abs(r[1] - s[1]) < 1
            vert = abs(p[0] - q[0]) < 1 and abs(r[0] - s[0]) < 1
            if horiz or vert:
                k = 1 if horiz else 0
                dist = abs(p[k] - r[k])
                a0, a1, b0, b1 = (min(p[1 - k], q[1 - k]), max(p[1 - k], q[1 - k]),
                                  min(r[1 - k], s[1 - k]), max(r[1 - k], s[1 - k]))
                solape = min(a1, b1) - max(a0, b0)
                if solape > 6 and dist < 2:
                    if (comun_ini and i == 0 and j == 0) or (comun_fin and i == len(sa) - 1 and j == len(sb) - 1):
                        continue
                    pen += 400
                elif solape > 20 and dist < 14:
                    pen += 60
            elif _cruza(p, q, r, s):
                pen += 50
    return pen


def _toca(p, q, caja, margen: float = 2.0) -> bool:
    """True si un tramo recto alineado con un eje entra en el interior de una caja (x, y, w, h)."""
    x, y, w, h = caja
    return (min(p[0], q[0]) < x + w - margen and max(p[0], q[0]) > x + margen
            and min(p[1], q[1]) < y + h - margen and max(p[1], q[1]) > y + margen)


def _diagonal_toca(p, q, caja, margen: float = 1.0) -> bool:
    """True si un segmento cualquiera (también oblicuo) entra en el interior de una caja encogida `margen` px."""
    x, y, w, h = caja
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
            r = qk / pk
            if pk < 0:
                if r > t1:
                    return False
                t0 = max(t0, r)
            else:
                if r < t0:
                    return False
                t1 = min(t1, r)
    return t0 < t1


def _dentro_caja(a, b, tol: float = 1.0) -> bool:
    """True si la caja a está dentro de la caja b."""
    return (a[0] >= b[0] - tol and a[1] >= b[1] - tol
            and a[0] + a[2] <= b[0] + b[2] + tol and a[1] + a[3] <= b[1] + b[3] + tol)


def lineas_ocupadas(textos, ancho: float, tam: int = 11) -> int:
    """Líneas que ocupan unos textos que se ajustan (envuelven) al ancho de su compartimento, con un pequeño margen
    de seguridad. El validador hace el mismo cálculo para avisar de texto cortado."""
    util = max(ancho - 10, 40)
    return sum(max(1, math.ceil(len(re.sub(r"<[^>]+>", "", t)) * PX_AJUSTE * tam / 11 / util)) for t in textos)


def hueco_para(*etiquetas: str, minimo: int = 90, margen: int = 40, tam: int = 11) -> int:
    """Separación horizontal entre dos formas para que quepa la etiqueta más larga que las une."""
    return max(minimo, max((ancho_texto(e, tam) for e in etiquetas), default=0) + margen)


def serpiente(n, columnas, ancho, alto, hueco_x, hueco_y, x0=40, y0=100):
    """Posiciones (x, y) de n formas en filas alternadas: la fila 1 va de izquierda a derecha, la 2 de derecha a
    izquierda, etc. Cada giro cae en la misma columna, así que todas las uniones son rectas: d.enlace_h dentro de
    una fila y d.enlace_v al cambiar de fila. Sirve para cadenas largas (estados, pasos) sin que el diagrama
    salga kilométrico."""
    posiciones = []
    for i in range(n):
        fila_, col = divmod(i, columnas)
        if fila_ % 2:
            col = columnas - 1 - col
        posiciones.append((x0 + col * (ancho + hueco_x), y0 + fila_ * (alto + hueco_y)))
    return posiciones


class Diagrama:
    def __init__(self, ident: str, nombre: str, ancho: int, alto: int) -> None:
        self.ident, self.nombre, self.ancho, self.alto = ident, nombre, ancho, alto
        self.celdas: list[str] = []
        self.geo: dict[str, tuple[float, float, float, float]] = {}
        self.contenedores: set[str] = set()  # paquetes y carriles: una línea puede cruzarlos
        self.pestanas: list[tuple[float, float, float, float]] = []  # pestañas de paquete: ninguna línea debe pasar bajo ellas
        self.etiquetas: dict[str, tuple] = {}  # texto de decisiones, actores y títulos de contenedor: nada debe pisarlos
        self.elipses: set[str] = set()  # casos de uso y demás óvalos: se esquivan por su contorno, no por su caja
        self.padres: dict[str, str] = {}
        self._rutas: list[tuple[str, list]] = []  # rutas ya trazadas, para que las nuevas no se monten sobre ellas
        self._salidas: set = set()  # puertos ya usados por enlace_auto
        self._roles: dict = {}  # (forma, puerto) -> {'s', 'e'}: si lo usa una salida, una entrada o ambas
        self._pasillos: dict[str, int] = {}  # rodeos por fuera ya trazados, para separarlos

    # ---------- primitivas ----------
    def v(self, ident, valor, estilo, x, y, w, h, padre="1"):
        self.celdas.append(
            f'<mxCell id="{ident}" value="{esc(valor)}" style="{estilo}" vertex="1" parent="{padre}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" /></mxCell>'
        )
        if padre == "1":
            self.geo[ident] = (x, y, w, h)
        elif padre in self.geo:  # hijo de un carril o paquete: se guarda su posición absoluta
            px, py = self.geo[padre][:2]
            self.geo[ident] = (px + x, py + y, w, h)
        self.padres[ident] = padre
        if ident in self.geo:
            caja = caja_etiqueta(valor, estilo, self.geo[ident]) or caja_titulo(valor, estilo, self.geo[ident])
            if caja:
                self.etiquetas[ident] = caja
            if estilo.split(";")[0] == "ellipse" and (valor or "").strip():
                self.elipses.add(ident)
        return ident

    def _x_etiqueta(self, estilo, origen, destino, puntos):
        """Posición (-1..1) de la etiqueta de una línea con codos: el centro de su tramo más largo, no el del recorrido
        total, que suele caer pegado a un codo y pisar el otro tramo."""
        if not (puntos and origen in self.geo and destino in self.geo):
            return 0
        def ancla(forma, kx, ky):
            m = re.search(rf"{kx}=([\d.]+);.*?{ky}=([\d.]+)", estilo)
            if not m:
                return None
            x, y, w, h = self.geo[forma]
            return (x + float(m.group(1)) * w, y + float(m.group(2)) * h)
        p0, p1 = ancla(origen, "exitX", "exitY"), ancla(destino, "entryX", "entryY")
        if not (p0 and p1):
            return 0
        ruta = [p0, *puntos, p1]
        largos = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(ruta, ruta[1:])]
        total = sum(largos)
        if total <= 0:
            return 0
        i = max(range(len(largos)), key=lambda k: largos[k])
        return round(2 * (sum(largos[:i]) + largos[i] / 2) / total - 1, 3)

    def e(self, ident, estilo, origen=None, destino=None, valor="", puntos=None, p_origen=None, p_destino=None):
        x_et = self._x_etiqueta(estilo, origen, destino, puntos) if valor else 0
        ruta = self._ruta_de(estilo, origen, destino, puntos)
        if ruta:
            self._rutas.append((ident, ruta))
        attrs = f' source="{origen}"' if origen else ""
        attrs += f' target="{destino}"' if destino else ""
        geo = ""
        if p_origen:
            geo += f'<mxPoint x="{p_origen[0]}" y="{p_origen[1]}" as="sourcePoint" />'
        if p_destino:
            geo += f'<mxPoint x="{p_destino[0]}" y="{p_destino[1]}" as="targetPoint" />'
        if puntos:
            geo += "<Array as=\"points\">" + "".join(f'<mxPoint x="{x}" y="{y}" />' for x, y in puntos) + "</Array>"
        x_attr = f' x="{x_et}"' if x_et else ""
        self.celdas.append(
            f'<mxCell id="{ident}" value="{esc(valor)}" style="{estilo}" edge="1" parent="1"{attrs}>'
            f'<mxGeometry{x_attr} relative="1" as="geometry">{geo}</mxGeometry></mxCell>'
        )
        return ident

    def _ruta_de(self, estilo, origen, destino, puntos):
        """Polilínea aproximada de una arista (anclas + puntos intermedios; en un codo sin puntos, una Z a mitad de
        camino) o None si no se puede calcular."""
        if not (origen in self.geo and destino in self.geo):
            return None
        puntos = puntos or []
        est = dict(p.split("=", 1) for p in estilo.split(";") if "=" in p)
        centro = lambda i: (self.geo[i][0] + self.geo[i][2] / 2, self.geo[i][1] + self.geo[i][3] / 2)

        def ancla(i, kx, ky, hacia):
            x, y, w, h = self.geo[i]
            if kx in est and ky in est:
                return (x + float(est[kx]) * w, y + float(est[ky]) * h)
            cx, cy = centro(i)
            dx, dy = hacia[0] - cx, hacia[1] - cy
            if not dx and not dy:
                return (cx, cy)
            k = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
            return (cx + dx * k, cy + dy * k)

        p0 = ancla(origen, "exitX", "exitY", puntos[0] if puntos else centro(destino))
        p1 = ancla(destino, "entryX", "entryY", puntos[-1] if puntos else centro(origen))
        alineada = abs(p0[0] - p1[0]) < 1 or abs(p0[1] - p1[1]) < 1
        if puntos or "orthogonalEdgeStyle" not in estilo or alineada:
            return [p0, *puntos, p1]
        if est.get("exitX") in ("0", "1"):
            xm = (p0[0] + p1[0]) / 2
            return [p0, (xm, p0[1]), (xm, p1[1]), p1]
        ym = (p0[1] + p1[1]) / 2
        return [p0, (p0[0], ym), (p1[0], ym), p1]

    def etiqueta(self, arista, sufijo, texto, extremo, dx, dy):
        """Etiqueta en un extremo de la arista (extremo -1 = origen, 1 = destino)."""
        self.celdas.append(
            f'<mxCell id="{arista}-{sufijo}" value="{esc(texto)}" '
            'style="edgeLabel;resizable=0;html=1;align=center;verticalAlign=middle;fontSize=11;labelBackgroundColor=none;" '
            f'vertex="1" connectable="0" parent="{arista}">'
            f'<mxGeometry x="{extremo}" relative="1" as="geometry"><mxPoint x="{dx}" y="{dy}" as="offset" /></mxGeometry></mxCell>'
        )

    # ---------- utilidades de posición ----------
    def fx(self, ident, x_abs):
        x, _, w, _ = self.geo[ident]
        return round((x_abs - x) / w, 4)

    def fy(self, ident, y_abs):
        _, y, _, h = self.geo[ident]
        return round((y_abs - y) / h, 4)

    def enlace_h(self, a, b):
        """(salida, entrada) para unir a -> b con una línea perfectamente horizontal, a la y común de ambas.
        Úsalo cuando b está a la derecha o izquierda de a: evita líneas torcidas entre formas de distinto alto."""
        xa, ya, wa, ha = self.geo[a]
        xb, yb, wb, hb = self.geo[b]
        y_ini, y_fin = max(ya, yb), min(ya + ha, yb + hb)
        y = (y_ini + y_fin) / 2 if y_ini < y_fin else ya + ha / 2
        derecha = xb > xa
        return (1 if derecha else 0, self.fy(a, y)), (0 if derecha else 1, self.fy(b, y))

    def enlace_v(self, a, b):
        """(salida, entrada) para unir a -> b con una línea perfectamente vertical, a la x común de ambas."""
        xa, ya, wa, ha = self.geo[a]
        xb, yb, wb, hb = self.geo[b]
        x_ini, x_fin = max(xa, xb), min(xa + wa, xb + wb)
        x = (x_ini + x_fin) / 2 if x_ini < x_fin else xa + wa / 2
        abajo = yb > ya
        return (self.fx(a, x), 1 if abajo else 0), (self.fx(b, x), 0 if abajo else 1)

    def _obstaculos(self, a, b, extra=()):
        """Cajas que una línea de a a b no debe atravesar: formas que no sean a, b, un contenedor ni algo contenido
        en a o b (elipses aparte), pestañas de paquete y textos de decisiones, actores y títulos."""
        extremos = [self.geo[a], self.geo[b]]
        formas = []
        for ident, caja in self.geo.items():
            if ident in (a, b, *extra) or ident in self.contenedores:
                continue
            if any(_dentro_caja(e, caja) or _dentro_caja(caja, e) for e in extremos):
                continue
            formas.append((ident, caja))
        return formas

    def _ruta_libre(self, ruta, a, b):
        """True si ningún tramo (recto, alineado con un eje) atraviesa una forma que no sea a, b, un contenedor
        (paquete, carril) ni algo contenido en a o b, ni pasa por un texto (decisión, actor, título del límite)."""
        segs = list(zip(ruta, ruta[1:]))
        if any(_toca(p, q, pestana, margen=1.0) for pestana in self.pestanas for p, q in segs):
            return False
        if any(_toca(p, q, caja, margen=-3.0) for caja in self.etiquetas.values() for p, q in segs):
            return False
        return not any(_toca(p, q, caja) for _, caja in self._obstaculos(a, b) for p, q in segs)

    def _contenedor_comun(self, a, b):
        """Caja del carril o paquete que contiene a la vez a a y a b (None si no comparten contenedor)."""
        pa, pb = self.padres.get(a, "1"), self.padres.get(b, "1")
        return self.geo[pa] if pa == pb and pa != "1" and pa in self.geo else None

    def _coste(self, ruta, a, b, puertos):
        """Cuánto cuesta una ruta candidata (menor es mejor): longitud y codos, puertos ya usados, salirse del lienzo
        o del carril, y montarse sobre otras líneas o cruzarlas."""
        segs = list(zip(ruta, ruta[1:]))
        coste = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in segs) / 15 + 6 * (len(segs) - 1)
        for p, rol in zip(puertos, "se"):  # reutilizar un puerto cuesta; usarlo de entrada y de salida, mucho más
            usos = self._roles.get(p, set())
            if usos:
                coste += 40 if rol in usos and len(usos) == 1 else 250
        cont = self._contenedor_comun(a, b)
        for x, y in ruta[1:-1]:
            if not (2 <= x <= self.ancho - 2 and 2 <= y <= self.alto - 2):
                coste += 2000
            if cont and not (cont[0] + 4 <= x <= cont[0] + cont[2] - 4 and cont[1] + 4 <= y <= cont[1] + cont[3] - 4):
                coste += 300
        for p, q in segs:  # una línea pegada al borde de un carril o paquete se confunde con él
            for ident in self.contenedores:
                x, y, w, h = self.geo[ident]
                if abs(p[0] - q[0]) < 1 and any(abs(p[0] - bx) < 8 for bx in (x, x + w)) \
                        and min(max(p[1], q[1]), y + h) - max(min(p[1], q[1]), y) > 20:
                    coste += 150
                if abs(p[1] - q[1]) < 1 and any(abs(p[1] - by) < 8 for by in (y, y + h)) \
                        and min(max(p[0], q[0]), x + w) - max(min(p[0], q[0]), x) > 20:
                    coste += 150
        for _, otra in self._rutas:
            coste += _roce(ruta, otra, comun_ini=ruta[0] == otra[0], comun_fin=ruta[-1] == otra[-1])
        return coste

    def enlace_auto(self, a, b):
        """(salida, entrada, puntos) para unir a -> b con una ruta fija, de modo que draw.io no la decida al abrir el
        archivo (donde puede cruzar formas o pisar textos). Genera candidatas (recta, codo en L, codo en L al revés,
        Z, y rodeos por la izquierda, la derecha, arriba y abajo), descarta las que atraviesan una forma o un texto
        (también el de las decisiones) y se queda con la de menor coste: corta, con pocos codos, sin montarse ni
        cruzar las líneas ya trazadas, sin reutilizar puertos y sin salirse del carril o del lienzo. Si ninguna
        sirve devuelve la menos mala y el validador avisa: entonces mueve las formas o pasa salida, entrada y puntos."""
        xa, ya, wa, ha = self.geo[a]
        xb, yb, wb, hb = self.geo[b]
        cxa, cya, cxb, cyb = xa + wa / 2, ya + ha / 2, xb + wb / 2, yb + hb / 2
        derecha, abajo = cxb > cxa, cyb > cya
        cont = self._contenedor_comun(a, b)
        n_izq, n_der = self._pasillos.get("izq", 0), self._pasillos.get("der", 0)
        borde_i = min(xa, xb) - PASILLO - 12 * n_izq
        borde_d = max(xa + wa, xb + wb) + PASILLO + 12 * n_der
        borde_a = min(ya, yb) - PASILLO - 12 * self._pasillos.get("arr", 0)
        borde_b = max(ya + ha, yb + hb) + PASILLO + 12 * self._pasillos.get("aba", 0)
        if cont:  # un rodeo no debe salirse del carril: se acerca a las formas si hace falta
            borde_i = max(borde_i, cont[0] + 10)
            borde_d = min(borde_d, cont[0] + cont[2] - 10)
        cand = []
        if min(xa + wa, xb + wb) - max(xa, xb) >= 20:
            cand.append((*self.enlace_v(a, b), None, None))
        if min(ya + ha, yb + hb) - max(ya, yb) >= 20:
            cand.append((*self.enlace_h(a, b), None, None))
        cand.append(((1 if derecha else 0, 0.5), (0.5, 0 if abajo else 1), [(cxb, cya)], None))  # L
        cand.append(((0.5, 1 if abajo else 0), (0 if derecha else 1, 0.5), [(cxa, cyb)], None))  # L al revés
        if abs(cxb - cxa) > 1 and ((xb > xa + wa) if derecha else (xb + wb < xa)):  # Z horizontal entre lados enfrentados
            mx = ((xa + wa + xb) / 2) if derecha else ((xb + wb + xa) / 2)
            cand.append(((1 if derecha else 0, 0.5), (0 if derecha else 1, 0.5), [(mx, cya), (mx, cyb)], None))
        if abs(cyb - cya) > 1 and ((yb > ya + ha) if abajo else (yb + hb < ya)):  # Z vertical entre lados enfrentados
            my = ((ya + ha + yb) / 2) if abajo else ((yb + hb + ya) / 2)
            cand.append(((0.5, 1 if abajo else 0), (0.5, 0 if abajo else 1), [(cxa, my), (cxb, my)], None))
        # rodeos: a la distancia base y pegados a cada forma que se interponga en el trayecto
        def pasillos(lado, base, desde, hasta, extra):
            """Coordenadas posibles de un rodeo vertical (izq, der) u horizontal (arr, aba) entre `desde` y `hasta`."""
            vertical = lado in ("izq", "der")
            cajas = [self.geo[a], self.geo[b], *(c for _, c in self._obstaculos(a, b)), *self.etiquetas.values()]
            cajas = [c for c in cajas if (c[1] < hasta and c[1] + c[3] > desde if vertical
                                          else c[0] < hasta and c[0] + c[2] > desde)]
            if lado == "der":
                pos = [c[0] + c[2] + 16 + extra for c in cajas]
            elif lado == "izq":
                pos = [c[0] - 16 - extra for c in cajas]
            elif lado == "aba":
                pos = [c[1] + c[3] + 16 + extra for c in cajas]
            else:
                pos = [c[1] - 16 - extra for c in cajas]
            sentido = 1 if lado in ("der", "aba") else -1
            pos = [p for p in pos if (p - base) * sentido > 0]
            return [base, *sorted(set(round(p, 1) for p in pos), key=lambda p: abs(p - base))[:4]]

        for xi in pasillos("izq", borde_i, min(cya, cyb), max(cya, cyb), 12 * n_izq):
            cand.append(((0, 0.5), (0, 0.5), [(xi, cya), (xi, cyb)], "izq"))
        for xd in pasillos("der", borde_d, min(cya, cyb), max(cya, cyb), 12 * n_der):
            cand.append(((1, 0.5), (1, 0.5), [(xd, cya), (xd, cyb)], "der"))
        for ya_ in pasillos("arr", borde_a, min(cxa, cxb), max(cxa, cxb), 12 * self._pasillos.get("arr", 0)):
            cand.append(((0.5, 0), (0.5, 0), [(cxa, ya_), (cxb, ya_)], "arr"))
        for yb_ in pasillos("aba", borde_b, min(cxa, cxb), max(cxa, cxb), 12 * self._pasillos.get("aba", 0)):
            cand.append(((0.5, 1), (0.5, 1), [(cxa, yb_), (cxb, yb_)], "aba"))

        def absoluta(c):
            return [(xa + c[0][0] * wa, ya + c[0][1] * ha), *(c[2] or []), (xb + c[1][0] * wb, yb + c[1][1] * hb)]

        def valor(c):
            ruta = absoluta(c)
            libre = self._ruta_libre(ruta, a, b)
            return self._coste(ruta, a, b, [(a, c[0]), (b, c[1])]) + (0 if libre else 100000)

        elegida = min(cand, key=valor)  # a igualdad, la primera: recta, L, Z, rodeos
        self._salidas.update({(a, elegida[0]), (b, elegida[1])})
        self._roles.setdefault((a, elegida[0]), set()).add("s")
        self._roles.setdefault((b, elegida[1]), set()).add("e")
        if elegida[3]:
            self._pasillos[elegida[3]] = self._pasillos.get(elegida[3], 0) + 1
        return elegida[0], elegida[1], elegida[2]

    def ruta_diagonal(self, a, b, entrada=None, margen: float = 12.0, salida=None):
        """Puntos intermedios para una línea recta con quiebres (asociaciones de casos de uso) de a hacia b que no
        atraviesa ninguna forma, ni el texto de un actor o del límite del sistema. Devuelve [] si la recta directa
        ya está libre. Camino más corto por las esquinas (a `margen` px) de los obstáculos; los óvalos se esquivan
        por su contorno. entrada: ancla (0..1) en b donde llega la línea; sin ella, el borde de b hacia a."""
        xa, ya, wa, ha = self.geo[a]
        xb, yb, wb, hb = self.geo[b]
        origen = (xa + salida[0] * wa, ya + salida[1] * ha) if salida else (xa + wa / 2, ya + ha / 2)
        destino = (xb + entrada[0] * wb, yb + entrada[1] * hb) if entrada else (xb + wb / 2, yb + hb / 2)
        formas = [(i, c) for i, c in self._obstaculos(a, b)]
        cajas = [(c, i in self.elipses) for i, c in formas] + [(c, False) for c in self.etiquetas.values()]
        propia = (self.geo[b], b in self.elipses)

        def libre(p, q):
            for caja, elipse in cajas:
                if _en_elipse(p, q, caja, 1.0) if elipse else _diagonal_toca(p, q, caja, 1.0):
                    return False
            caja, elipse = propia  # la propia forma de destino se atraviesa solo en el último tramo, hasta su borde
            if q != destino and (_en_elipse(p, q, caja, 3.0) if elipse else _diagonal_toca(p, q, caja, 3.0)):
                return False
            return True

        nodos = [origen, destino]
        for caja, _ in cajas:
            x, y, w, h = caja
            nodos += [(x - margen, y - margen), (x + w + margen, y - margen),
                      (x - margen, y + h + margen), (x + w + margen, y + h + margen)]
        if libre(origen, destino):
            return []
        # Dijkstra con coste = longitud + 30 por quiebre
        import heapq
        mejor = {0: 0.0}
        previo: dict[int, int] = {}
        cola = [(0.0, 0)]
        while cola:
            c, i = heapq.heappop(cola)
            if i == 1:
                break
            if c > mejor.get(i, 1e18):
                continue
            for j in range(len(nodos)):
                if j == i or j == 0:
                    continue
                if not libre(nodos[i], nodos[j]):
                    continue
                nc = c + math.hypot(nodos[j][0] - nodos[i][0], nodos[j][1] - nodos[i][1]) + 30
                if nc < mejor.get(j, 1e18):
                    mejor[j], previo[j] = nc, i
                    heapq.heappush(cola, (nc, j))
        if 1 not in previo:
            return []
        camino, k = [], previo[1]
        while k != 0:
            camino.append((round(nodos[k][0], 1), round(nodos[k][1], 1)))
            k = previo[k]
        camino = camino[::-1]
        # un tramo casi horizontal o vertical se ve como un error de dibujo: se endereza si sigue libre
        for i in range(len(camino)):
            previo_p = origen if i == 0 else camino[i - 1]
            sig = destino if i == len(camino) - 1 else camino[i + 1]
            x, y = camino[i]
            for ref in (previo_p, sig):
                dx, dy = abs(x - ref[0]), abs(y - ref[1])
                if 0.5 < dy <= 40 and dx >= 2 * dy:
                    nuevo_p = (x, ref[1])
                elif 0.5 < dx <= 40 and dy >= 2 * dx:
                    nuevo_p = (ref[0], y)
                else:
                    continue
                trial = camino[:i] + [nuevo_p] + camino[i + 1:]
                ruta = [origen, *trial, destino]
                if all(libre(p, q) for p, q in zip(ruta, ruta[1:])):
                    camino = trial
                    x, y = nuevo_p
        return camino

    def guardar(self, ruta: Path) -> None:
        cuerpo = "\n        ".join(self.celdas)
        xml = f"""<mxfile host="Claude Code" agent="Claude Code" version="24.7.17">
  <diagram id="{self.ident}" name="{esc(self.nombre)}">
    <mxGraphModel dx="{self.ancho}" dy="{self.alto}" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.ancho}" pageHeight="{self.alto}" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        {cuerpo}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(xml, encoding="utf-8")


# ---------- estilos comunes ----------
TEXTO = "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;"
NOTA = ("shape=note;whiteSpace=wrap;html=1;backgroundOutline=1;size=12;fillColor=#ffffff;strokeColor=#000000;"
        "fontSize=10;align=left;verticalAlign=top;spacingLeft=6;spacingRight=6;spacingTop=4;")


def titulo(d: Diagrama, texto: str, subtitulo: str) -> None:
    d.v("titulo", texto, TEXTO + "fontSize=18;fontStyle=1;", 20, 6, 900, 28)
    d.v("subtitulo", subtitulo, TEXTO + "fontSize=11;fontColor=#555555;", 20, 32, 900, 20)


def ancho_pestana(nombre: str) -> int:
    """Ancho de la pestaña de un paquete para que quepa su título (negrita, 12 px)."""
    return max(80, int(ancho_texto(nombre, 12) * 1.15) + 28)


def paquete(d, ident, nombre, x, y, w, h, relleno, borde, tab=None, lado="left"):
    """Paquete (carpeta UML). La pestaña se ajusta al título; las líneas no deben pasar por debajo de ella:
    deja la primera forma del paquete a la derecha de x + ancho_pestana(nombre) si le llegan líneas desde arriba."""
    tab = tab or ancho_pestana(nombre)
    estilo = (f"shape=folder;fontStyle=1;tabWidth={tab};tabHeight=24;tabPosition={lado};html=1;whiteSpace=wrap;"
              f"verticalAlign=top;align={lado};spacingLeft=8;spacingRight=8;spacingTop=2;fontSize=12;"
              f"fillColor={relleno};strokeColor={borde};")
    d.contenedores.add(ident)
    d.pestanas.append((x + w - tab if lado == "right" else x, y, tab, 24))
    return d.v(ident, nombre, estilo, x, y, w, h)


# ---------- diagrama de clases ----------
def clase(d, ident, nombre, atributos, operaciones, x, y, w, relleno="#ffffff", borde="#000000",
          abstracta=False, restriccion=None):
    titulo_html = f"<i>{nombre}</i>" if abstracta else nombre
    if abstracta:
        titulo_html += "<br><span style=\"font-weight:normal\">{abstract}</span>"
    if restriccion:
        titulo_html += f"<br><span style=\"font-weight:normal\">{restriccion}</span>"
    inicio = 40 if (abstracta or restriccion) else 26
    alto_a = LINEA * lineas_ocupadas(atributos, w) + 8 if atributos else 10
    alto_o = LINEA * lineas_ocupadas(operaciones, w) + 8 if operaciones else 10
    alto = inicio + alto_a + 8 + alto_o
    d.v(ident, titulo_html,
        "swimlane;fontStyle=1;align=center;verticalAlign=top;childLayout=stackLayout;horizontal=1;"
        f"startSize={inicio};horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;"
        f"marginBottom=0;html=1;whiteSpace=wrap;fillColor={relleno};strokeColor={borde};swimlaneFillColor=#ffffff;fontSize=12;",
        x, y, w, alto)
    texto = ("text;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=4;spacingRight=4;"
             "overflow=hidden;rotatable=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;whiteSpace=wrap;html=1;fontSize=11;")
    d.v(f"{ident}-a", "<br>".join(atributos), texto, 0, inicio, w, alto_a, padre=ident)
    d.v(f"{ident}-l", "", "line;strokeWidth=1;fillColor=none;align=left;verticalAlign=middle;spacingTop=-1;"
        "spacingLeft=3;spacingRight=3;rotatable=0;labelPosition=right;points=[];portConstraint=eastwest;strokeColor=inherit;",
        0, inicio + alto_a, w, 8, padre=ident)
    d.v(f"{ident}-o", "<br>".join(operaciones), texto, 0, inicio + alto_a + 8, w, alto_o, padre=ident)
    return (x, y, w, alto)


def clasificador(d, ident, estereotipo, nombre, valores, x, y, w, relleno="#ffffff", borde="#000000"):
    """Enumeración o tipo de dato: un solo compartimento."""
    alto_v = LINEA * lineas_ocupadas(valores, w) + 8
    alto = 40 + alto_v
    d.v(ident, f"<span style=\"font-weight:normal\">«{estereotipo}»</span><br>{nombre}",
        "swimlane;fontStyle=1;align=center;verticalAlign=top;childLayout=stackLayout;horizontal=1;startSize=40;"
        "horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;marginBottom=0;html=1;"
        f"whiteSpace=wrap;fillColor={relleno};strokeColor={borde};swimlaneFillColor=#ffffff;fontSize=11;",
        x, y, w, alto)
    d.v(f"{ident}-a", "<br>".join(valores),
        "text;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=4;spacingRight=4;overflow=hidden;"
        "rotatable=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;whiteSpace=wrap;html=1;fontSize=11;",
        0, 40, w, alto_v, padre=ident)
    return (x, y, w, alto)


ESTILO_RELACION = {
    "asoc": "endArrow=none;",
    "comp": "endArrow=diamondThin;endFill=1;endSize=16;",
    "agreg": "endArrow=diamondThin;endFill=0;endSize=16;",
    "gen": "endArrow=block;endFill=0;endSize=14;",
    "dep": "dashed=1;endArrow=open;endSize=10;",
}


def _direccion(punto):
    """Dirección en la que sale una línea por un punto de anclaje (0..1) del borde, o None si es interior."""
    if punto is None:
        return None
    x, y = punto
    if x <= 0:
        return (-1, 0)
    if x >= 1:
        return (1, 0)
    if y <= 0:
        return (0, -1)
    if y >= 1:
        return (0, 1)
    return None


def _desplazamiento(d, forma, otro, ancla, hacia):
    """(dx, dy) para una multiplicidad junto a `forma`: a lo largo de la línea y a un lado, sin tocar forma ni línea."""
    direccion = _direccion(ancla)
    if direccion is None and forma in d.geo:
        x, y, w, h = d.geo[forma]
        cx, cy = x + w / 2, y + h / 2
        if hacia is None and otro in d.geo:
            ox, oy, ow, oh = d.geo[otro]
            hacia = (ox + ow / 2, oy + oh / 2)
        if hacia is not None:
            vx, vy = hacia[0] - cx, hacia[1] - cy
            direccion = (1 if vx > 0 else -1, 0) if abs(vx) >= abs(vy) else (0, 1 if vy > 0 else -1)
    if direccion is None:
        return (0, -16)
    dx, dy = direccion
    return (dx * 24, -16) if dx else (16, dy * 24)


def relacion(d, ident, origen, destino, tipo="asoc", nombre="", m_origen=None, m_destino=None,
             salida=None, entrada=None, puntos=None, recta=False):
    """Relación entre clases. En composición y agregación el destino es el todo.
    m_origen / m_destino: la multiplicidad como texto ("0..*"), que se coloca sola junto al extremo, o como
    (texto, dx, dy) si quieres fijar tú el desplazamiento."""
    estilo = "html=1;rounded=0;fontSize=11;labelBackgroundColor=#ffffff;" + ESTILO_RELACION[tipo]
    if not (salida or entrada or puntos or recta) and origen in d.geo and destino in d.geo:
        salida, entrada, puntos = d.enlace_auto(origen, destino)  # nunca dejes la ruta a draw.io
    if not recta:
        estilo += "edgeStyle=orthogonalEdgeStyle;"
    if salida:
        estilo += f"exitX={salida[0]};exitY={salida[1]};exitDx=0;exitDy=0;"
    if entrada:
        estilo += f"entryX={entrada[0]};entryY={entrada[1]};entryDx=0;entryDy=0;"
    d.e(ident, estilo, origen, destino, nombre, puntos)
    if m_origen:
        if isinstance(m_origen, str):
            m_origen = (m_origen, *_desplazamiento(d, origen, destino, salida, puntos[0] if puntos else None))
        d.etiqueta(ident, "mo", m_origen[0], -1, m_origen[1], m_origen[2])
    if m_destino:
        if isinstance(m_destino, str):
            m_destino = (m_destino, *_desplazamiento(d, destino, origen, entrada, puntos[-1] if puntos else None))
        d.etiqueta(ident, "md", m_destino[0], 1, m_destino[1], m_destino[2])


# ---------- máquinas de estado y actividades ----------
ESTADO = "rounded=1;whiteSpace=wrap;html=1;arcSize=40;fillColor=#ffffff;strokeColor=#000000;fontSize=11;"
INICIAL = "ellipse;html=1;fillColor=#000000;strokeColor=#000000;"
FINAL = "ellipse;html=1;shape=endState;fillColor=#000000;strokeColor=#000000;"
FINAL_FLUJO = "ellipse;shape=sumEllipse;perimeter=ellipsePerimeter;html=1;backgroundOutline=1;fillColor=#ffffff;strokeColor=#000000;"
ACCION = "rounded=1;whiteSpace=wrap;html=1;arcSize=30;fillColor=#ffffff;strokeColor=#000000;fontSize=11;"
# La pregunta va arriba a la izquierda del rombo: así no tapa ninguno de sus cuatro puertos (entrada arriba, salidas
# a los lados y abajo) ni se monta con las guardas [sí] / [no]. DECISION_IZQ es la variante antigua, a media altura.
DECISION = ("rhombus;html=1;fillColor=#ffffff;strokeColor=#000000;fontSize=10;labelPosition=left;"
            "verticalLabelPosition=top;align=right;verticalAlign=bottom;spacingRight=2;whiteSpace=nowrap;")
DECISION_IZQ = DECISION.replace("verticalLabelPosition=top", "verticalLabelPosition=middle").replace(
    "verticalAlign=bottom", "verticalAlign=middle").replace("spacingRight=2", "spacingRight=4")
ENVIO = "html=1;shape=mxgraph.sysml.sendSigAct;whiteSpace=wrap;align=center;fillColor=#ffffff;strokeColor=#000000;fontSize=11;"
RECEPCION = "html=1;shape=mxgraph.sysml.accEvent;whiteSpace=wrap;align=center;fillColor=#ffffff;strokeColor=#000000;fontSize=11;"
TIEMPO = ("shape=collate;html=1;fillColor=#ffffff;strokeColor=#000000;labelPosition=center;verticalLabelPosition=bottom;"
          "align=center;verticalAlign=top;fontSize=11;whiteSpace=nowrap;")
FLUJO = "html=1;rounded=0;endArrow=open;endSize=8;fontSize=11;labelBackgroundColor=#ffffff;"
FLUJO_ORTO = FLUJO + "edgeStyle=orthogonalEdgeStyle;"
MARCO = "shape=umlFrame;whiteSpace=wrap;html=1;width={w};height=26;fillColor=none;strokeColor=#000000;fontSize=12;fontStyle=1;"


def puntos_estilo(salida=None, entrada=None):
    estilo = ""
    if salida:
        estilo += f"exitX={salida[0]};exitY={salida[1]};exitDx=0;exitDy=0;"
    if entrada:
        estilo += f"entryX={entrada[0]};entryY={entrada[1]};entryDx=0;entryDy=0;"
    return estilo
