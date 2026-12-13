"""Diagramas de casos de uso: límite del sistema, paquetes, casos, actores y relaciones.

Los contenedores (límite y paquetes) tienen hijos con coordenadas relativas en draw.io. Para no calcularlas a mano,
`contenido()` recibe coordenadas ABSOLUTAS y las convierte. Usa siempre `contenido()` para todo lo que va dentro
de un contenedor, y los ayudantes de este módulo (`paquete_uc`, `caso`).
"""

from drawio import PX_AJUSTE, Diagrama

LIMITE = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;verticalAlign=top;fontStyle=1;"
          "fontSize=14;spacingTop=6;container=1;collapsible=0;")
CASO = "ellipse;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontSize=11;"
# Caso fuera del alcance (por ejemplo "fuera del alcance de esta entrega"): gris y discontinuo
CASO_FUERA = CASO + "fillColor=#eeeeee;dashed=1;"
# Los primeros píxeles del límite del sistema los ocupa su título: ninguna forma debe empezar ahí
TITULO_LIMITE = 40
PERSONA = "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fontSize=11;"
# Actor con la etiqueta arriba: úsalo cuando las generalizaciones llegan por debajo
PERSONA_ETIQUETA_ARRIBA = PERSONA.replace("verticalLabelPosition=bottom;verticalAlign=top;",
                                          "verticalLabelPosition=top;verticalAlign=bottom;")
ASOCIACION = "endArrow=none;html=1;rounded=0;"
DEPENDENCIA = "endArrow=open;endSize=10;dashed=1;html=1;rounded=0;fontSize=11;labelBackgroundColor=#ffffff;"
GENERALIZACION = "endArrow=block;endFill=0;endSize=12;html=1;rounded=0;"
ANCLA = "endArrow=none;dashed=1;html=1;rounded=0;strokeColor=#666666;"


def contenido(d: Diagrama, ident, valor, estilo, x, y, w, h, padre="1"):
    """Como Diagrama.v, pero con coordenadas absolutas aunque el padre sea un contenedor.
    El registro de posiciones vive en el propio diagrama, así que no se mezcla entre diagramas."""
    origenes = d.__dict__.setdefault("_origenes", {"1": (0, 0)})
    px, py = origenes[padre]
    d.v(ident, valor, estilo, x - px, y - py, w, h, padre)
    origenes[ident] = (x, y)
    return ident


def paquete_uc(d: Diagrama, ident, nombre, x, y, w, h, relleno, borde, tab, padre):
    """Paquete (subsistema) dentro del límite del sistema."""
    estilo = (f"shape=folder;fontStyle=1;tabWidth={tab};tabHeight=24;tabPosition=left;html=1;whiteSpace=wrap;"
              "verticalAlign=top;align=left;spacingLeft=8;spacingTop=2;fontSize=12;container=1;collapsible=0;"
              f"fillColor={relleno};strokeColor={borde};")
    return contenido(d, ident, nombre, estilo, x, y, w, h, padre)


def partir(texto, w=210):
    """Parte `texto` en líneas (lista) que quepan en un óvalo de ancho w: cada línea ocupa como mucho ~60 % del ancho,
    porque en los extremos de la elipse el contorno se estrecha y un texto largo se sale de él."""
    maximo = max(12, int(0.6 * w / PX_AJUSTE))
    lineas, actual = [], ""
    for palabra in texto.split():
        if actual and len(actual) + 1 + len(palabra) > maximo:
            lineas.append(actual)
            actual = palabra
        else:
            actual = f"{actual} {palabra}".strip()
    return lineas + ([actual] if actual else [])


def alto_caso(n_lineas, w=210):
    """Alto del óvalo para n_lineas de texto (contando el código): las de arriba y abajo caen donde el contorno se
    estrecha, así que hace falta más alto que el texto. Mínimo 64."""
    return max(64, int(n_lineas * 16 / 0.72) + 8)


def caso(d: Diagrama, ident, codigo, nombre, x, y, padre, w=210, h=None, fuera_de_alcance=False, nota=""):
    """Caso de uso: óvalo con el código en negrita y el nombre (infinitivo + objeto). El texto se parte en líneas y
    el alto se ajusta solo (h=None). fuera_de_alcance=True lo dibuja gris y discontinuo; nota="fuera del alcance de esta entrega"
    va entre paréntesis en una línea aparte."""
    lineas = [f"<b>{codigo}</b>", *partir(nombre, w)] + ([f"({nota})"] if nota else [])
    if h is None:
        h = alto_caso(len(lineas), w)
    return contenido(d, ident, "<br>".join(lineas), CASO_FUERA if fuera_de_alcance else CASO, x, y, w, h, padre)


def lado(salida=None, entrada=None):
    estilo = ""
    if salida:
        estilo += f"exitX={salida[0]};exitY={salida[1]};exitDx=0;exitDy=0;"
    if entrada:
        estilo += f"entryX={entrada[0]};entryY={entrada[1]};entryDx=0;entryDy=0;"
    return estilo


def asociacion(d: Diagrama, actor, cu, entrada, salida=None, puntos=None):
    """Asociación actor - caso de uso. Los actores de la izquierda entran por el borde izquierdo del óvalo
    (entrada=(0, y)) y los de la derecha por el derecho (entrada=(1, y)); varía y para que no se encimen.
    Si la recta directa atravesaría otro óvalo o el texto de un actor, la línea se quiebra sola para esquivarlo
    (d.ruta_diagonal); pasa puntos=[...] para fijar tú el recorrido."""
    if entrada and entrada[0] in (0, 1) and actor in d.geo and cu in d.geo:
        # el actor a la derecha del óvalo entra por su borde derecho y el de la izquierda por el izquierdo
        a, o = d.geo[actor], d.geo[cu]
        a_la_derecha = a[0] + a[2] / 2 > o[0] + o[2] / 2
        entrada = (1 if a_la_derecha else 0, entrada[1])
    if salida is None and actor in d.geo and cu in d.geo:
        a, o = d.geo[actor], d.geo[cu]  # el actor sale por el lado que mira al óvalo, a la altura de los brazos
        salida = (1 if o[0] + o[2] / 2 > a[0] + a[2] / 2 else 0, 0.35)
    if puntos is None and entrada and salida and actor in d.geo and cu in d.geo:
        a, o = d.geo[actor], d.geo[cu]  # una recta casi horizontal pero no del todo parece un error: se alinea el actor
        y_dest = o[1] + entrada[1] * o[3]
        dx, dy = abs(o[0] + entrada[0] * o[2] - (a[0] + salida[0] * a[2])), abs(y_dest - (a[1] + salida[1] * a[3]))
        frac = (y_dest - a[1]) / a[3]
        if 0.5 < dy <= 12 and dx >= 4 * dy and 0.1 <= frac <= 0.9:
            salida = (salida[0], round(frac, 4))
    if puntos is None:
        puntos = d.ruta_diagonal(actor, cu, entrada, salida=salida) or None
    d.e(f"a-{actor}-{cu}", ASOCIACION + lado(salida, entrada), actor, cu, "", puntos)


def include(d: Diagrama, base, incluido, salida, entrada, puntos=None):
    """«include»: flecha discontinua DESDE el caso base HACIA el incluido."""
    d.e(f"inc-{base}-{incluido}", DEPENDENCIA + lado(salida, entrada), base, incluido, "«include»", puntos)


def extend(d: Diagrama, extension, base, salida, entrada, puntos=None):
    """«extend»: DESDE el caso que extiende HACIA el base. Pon la condición en una nota."""
    d.e(f"ext-{extension}-{base}", DEPENDENCIA + lado(salida, entrada), extension, base, "«extend»", puntos)


def generalizacion(d: Diagrama, hijo, padre, salida, entrada):
    """Generalización: del hijo hacia el padre (punta triangular vacía). Sirve para actores y casos de uso."""
    d.e(f"g-{hijo}-{padre}", GENERALIZACION + lado(salida, entrada), hijo, padre)
