"""Diagramas de componentes y de despliegue: componentes, interfaces (piruleta y socket), nodos y caminos."""

from drawio import Diagrama, puntos_estilo
from paleta import BLANCO, NEGRO

COMPONENTE = ("rounded=0;whiteSpace=wrap;html=1;fontSize=11;align=center;verticalAlign=middle;spacingTop=6;"
              "fillColor={r};strokeColor={b};")
ICONO_COMPONENTE = "shape=module;jettyWidth=8;jettyHeight=4;html=1;fillColor=#ffffff;strokeColor=#000000;"
BASE_DATOS = ("shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=8;fontSize=9;"
              "fillColor=#ffffff;strokeColor=#000000;")
BOLA = "ellipse;html=1;aspect=fixed;fillColor=#ffffff;strokeColor=#000000;"
TALLO = "endArrow=none;html=1;rounded=0;strokeColor=#000000;"
SOCKET = "endArrow=halfCircle;endFill=0;endSize=10;html=1;rounded=0;strokeColor=#000000;"
DEPENDENCIA = "endArrow=open;endSize=10;dashed=1;html=1;rounded=0;fontSize=10;labelBackgroundColor=#ffffff;"
TEXTO_INTERFAZ = "text;html=1;fontSize=10;verticalAlign=middle;whiteSpace=nowrap;"
CAMINO = "endArrow=none;html=1;rounded=0;fontSize=10;labelBackgroundColor=#ffffff;strokeColor=#000000;"


def componente(d: Diagrama, ident, nombre, detalle, x, y, w, h, relleno, borde, estereotipo="componente",
               icono=True):
    """Componente UML con su estereotipo, nombre en negrita y una línea de detalle opcional."""
    texto = f"«{estereotipo}»<br><b>{nombre}</b>"
    if detalle:
        texto += f"<br><span style=\"font-size:10px\">{detalle}</span>"
    d.v(ident, texto, COMPONENTE.format(r=relleno, b=borde), x, y, w, h)
    if icono:
        d.v(f"{ident}-ic", "", ICONO_COMPONENTE, w - 24, 6, 16, 18, padre=ident)


def interfaz(d: Diagrama, ident, proveedor, cx, cy, texto, lado, salida, caja_texto=None):
    """Interfaz ofrecida (piruleta): bola de 16 px unida al proveedor.
    (cx, cy): centro de la bola. lado: dónde va el nombre ('der', 'izq' o 'arriba').
    salida: punto del borde del proveedor donde nace el tallo, en 0..1."""
    d.v(ident, "", BOLA, cx - 8, cy - 8, 16, 16)
    d.e(f"{ident}-t", TALLO + puntos_estilo(salida), proveedor, ident)
    if caja_texto is None:
        ancho = 90 if lado in ("der", "izq") else 120
        caja_texto = {
            "der": (cx + 12, cy - 14, ancho, 28),
            "izq": (cx - 12 - ancho, cy - 14, ancho, 28),
            "arriba": (cx - ancho / 2, cy - 38, ancho, 28),
        }[lado]
    alineado = {"der": "align=left;", "izq": "align=right;", "arriba": "align=center;"}[lado]
    d.v(f"{ident}-n", texto, TEXTO_INTERFAZ + alineado, *caja_texto)


def usa(d: Diagrama, ident, consumidor, bola, salida, puntos=None):
    """Interfaz requerida (socket): la línea termina en el centro de la bola con un medio círculo."""
    estilo = SOCKET + puntos_estilo(salida) + "entryX=0.5;entryY=0.5;entryDx=0;entryDy=0;entryPerimeter=0;"
    d.e(ident, estilo, consumidor, bola, puntos=puntos)


def dependencia(d: Diagrama, ident, origen, destino, etiqueta="«usa»", salida=None, entrada=None, puntos=None,
                auto=False):
    """Dependencia punteada entre dos componentes o paquetes. Por defecto, sin salida, entrada ni puntos, draw.io
    traza una recta entre ambos. Con auto=True la ruta la fija d.enlace_auto (ortogonal, sin cruzar formas ni
    montarse sobre otras líneas): úsalo en diagramas con rejilla ordenada; en uno con diagonales afinadas a mano
    déjalo en False."""
    estilo = DEPENDENCIA
    if auto and not (salida or entrada or puntos) and origen in d.geo and destino in d.geo:
        salida, entrada, puntos = d.enlace_auto(origen, destino)
        estilo += "edgeStyle=orthogonalEdgeStyle;"
    d.e(ident, estilo + puntos_estilo(salida, entrada), origen, destino, etiqueta, puntos)


def base_datos(d: Diagrama, ident, nombre, x, y, w=102, h=80):
    """Base de datos con el estereotipo «base de datos»."""
    return d.v(ident, f"«base de datos»<br>{nombre}", BASE_DATOS, x, y, w, h)


def nodo(d: Diagrama, ident, texto, x, y, w, h, relleno=BLANCO, borde=NEGRO, tam=12, fuente=12):
    """Nodo de despliegue (cubo). Pon el estereotipo en el texto: '«dispositivo»<br><b>Servidor</b>'."""
    d.v(ident, texto,
        "shape=cube;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;darkOpacity=0.05;darkOpacity2=0.1;"
        f"size={tam};verticalAlign=top;align=left;spacingLeft=10;spacingTop=2;fontSize={fuente};"
        f"fillColor={relleno};strokeColor={borde};", x, y, w, h)


def artefacto(d: Diagrama, ident, texto, x, y, w, h):
    """Artefacto desplegado, con su icono de hoja doblada."""
    d.v(ident, texto, "rounded=0;whiteSpace=wrap;html=1;fontSize=11;fillColor=#ffffff;strokeColor=#000000;",
        x, y, w, h)
    d.v(f"{ident}-ic", "", "shape=note;size=5;html=1;fillColor=#ffffff;strokeColor=#000000;", w - 20, 6, 12, 15,
        padre=ident)


def contenedor(d: Diagrama, ident, nombre, puerto, x, y, w=185, h=70, relleno=BLANCO, borde=NEGRO, extra=""):
    """Contenedor Docker dentro de un nodo de despliegue."""
    texto = f"«contenedor»<br><b>{nombre}</b> {puerto}" + (f"<br>{extra}" if extra else "")
    nodo(d, ident, texto, x, y, w, h, relleno, borde, tam=8, fuente=11)


def camino(d: Diagrama, ident, origen, destino, texto, salida=None, entrada=None, puntos=None):
    """Camino de comunicación entre nodos, con el protocolo escrito sobre la línea."""
    d.e(ident, CAMINO + puntos_estilo(salida, entrada), origen, destino, texto, puntos)
