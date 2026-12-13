"""Diagramas de actividades y de estados: carriles, flujos, transiciones y variantes de estilo."""

from drawio import FLUJO, FLUJO_ORTO, DECISION, DECISION_IZQ, TIEMPO, puntos_estilo

CARRIL = "swimlane;html=1;startSize=30;fontStyle=1;fontSize=13;swimlaneFillColor=#ffffff;"
ANCLA = "endArrow=none;dashed=1;html=1;rounded=0;strokeColor=#666666;"
# Región de expansión «iterative»: recuadro discontinuo que agrupa los pasos que se repiten
REGION = ("rounded=1;arcSize=4;dashed=1;fillColor=none;html=1;verticalAlign=top;align=left;spacingLeft=8;"
          "spacingTop=4;fontSize=11;strokeColor=#000000;")
# Estado compuesto (por ejemplo "Abierta" que agrupa Nueva, En curso y En revisión)
ESTADO_COMPUESTO = ("rounded=1;whiteSpace=wrap;html=1;arcSize=6;verticalAlign=top;align=right;spacingRight=10;"
                    "fontStyle=1;fillColor=#fafafa;strokeColor=#000000;fontSize=12;")
# DECISION ya lleva la pregunta arriba a la izquierda (no tapa ningún puerto); el nombre se conserva por compatibilidad
DECISION_ARRIBA = DECISION
# Evento de tiempo con el texto a la izquierda, para que la flecha que sale hacia abajo no lo tape
TIEMPO_IZQ = TIEMPO.replace("labelPosition=center;verticalLabelPosition=bottom;align=center;verticalAlign=top;",
                            "labelPosition=left;verticalLabelPosition=middle;align=right;verticalAlign=middle;"
                            "spacingRight=6;")


def carril(d, ident, nombre, x, y, w, h, relleno, borde):
    """Partición (carril) de un diagrama de actividades."""
    d.contenedores.add(ident)
    return d.v(ident, nombre, CARRIL + f"fillColor={relleno};strokeColor={borde};", x, y, w, h)


def flujo(d, ident, origen, destino, texto="", salida=None, entrada=None, puntos=None, orto=True,
          discontinua=False):
    """Flujo de control entre dos nodos. salida/entrada: (x, y) en 0..1 sobre el borde de cada figura.
    discontinua=True y orto=False sirve para el envío de señal que atiende una recepción de evento."""
    if orto and not (salida or entrada or puntos) and origen in d.geo and destino in d.geo:
        salida, entrada, puntos = d.enlace_auto(origen, destino)  # nunca dejes la ruta a draw.io
    estilo = (FLUJO_ORTO if orto else FLUJO) + puntos_estilo(salida, entrada)
    if discontinua:
        estilo += "dashed=1;"
    d.e(ident, estilo, origen, destino, texto, puntos)


def transicion(d, ident, origen, destino, texto="", salida=None, entrada=None, puntos=None, orto=False):
    """Transición de una máquina de estados: texto = 'evento [condición]'."""
    estilo = (FLUJO_ORTO if orto else FLUJO) + puntos_estilo(salida, entrada)
    d.e(ident, estilo, origen, destino, texto, puntos)


BARRA = "rounded=0;whiteSpace=wrap;html=1;fillColor=#000000;strokeColor=#000000;"


def barra(d, ident, x, y, largo=120, horizontal=True):
    """Barra de bifurcación o de unión (fork/join) para flujos paralelos. Une con flujo(..., salida/entrada)
    usando fracciones a lo largo de la barra: d.fx(ident, x_abs) en horizontal, d.fy(ident, y_abs) en vertical."""
    w, h = (largo, 6) if horizontal else (6, largo)
    return d.v(ident, "", BARRA, x, y, w, h)
