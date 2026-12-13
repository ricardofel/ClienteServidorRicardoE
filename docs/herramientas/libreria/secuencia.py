"""Diagramas de secuencia con notación BCE (boundary, control, entity). La posición vertical es AUTOMÁTICA.

Uso básico (no calcules ninguna coordenada):

    s = Secuencia(d, [("u", "Visitante", "actor"), ("ui", "Pantalla", "boundary"),
                      ("ctl", "Control", "control"), ("e", "Usuario", "entity")])
    s.msg("u", "ui", "ingresar credenciales")            # cada mensaje baja solo un paso
    with s.activo("ui"):                                   # barra de activación del participante
        s.msg("ui", "ctl", "autenticar(correo, clave)")
        with s.activo("ctl"):
            s.msg("ctl", "e", "buscarPorCorreo(correo)")
            s.msg("e", "ctl", "usuario", "resp")
            with s.marco("alt", "[hash coincide]") as alt:
                s.msg("ctl", "ui", "token", "resp")
                alt.sino("[hash no coincide]")
                s.msg("ctl", "ui", "error", "resp")
    s.terminar()                                           # ajusta altura de líneas de vida y tamaño de página

Reglas que garantiza:
- BCE obligatorio: todo participante es actor, boundary, control, entity o una caja con «estereotipo»
  (p. ej. "base de datos", "sistema externo"). Una caja lisa sin clasificar da error.
- Líneas de vida separadas 215 px; mensajes separados PASO px, así que las etiquetas no se pisan.
- Avisa si una etiqueta no cabe entre dos líneas de vida, o si un mensaje rompe las reglas BCE
  (actor solo con boundary; boundary con actor y control; entity solo con control y otras entity).
- Punta llena = síncrono, abierta = asíncrono, discontinua = respuesta (las respuestas no se validan en BCE).
"""

import re
from contextlib import contextmanager

from drawio import MARCO, TEXTO, Diagrama, ancho_texto

LINEA_VIDA = ("shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;dropTarget=0;"
              "collapsible=0;recursiveResize=0;outlineConnect=0;portConstraint=eastwest;size=44;fontSize=11;"
              "fillColor=#ffffff;strokeColor=#000000;")
ACTOR_VIDA = ("shape=umlLifeline;participant=umlActor;perimeter=lifelinePerimeter;html=1;container=0;dropTarget=0;"
              "collapsible=0;recursiveResize=0;outlineConnect=0;portConstraint=eastwest;size=40;verticalAlign=top;"
              "spacingTop=42;whiteSpace=nowrap;labelBackgroundColor=#ffffff;fontSize=11;fillColor=#ffffff;"
              "strokeColor=#000000;")


def _icono(tipo):
    return ACTOR_VIDA.replace("participant=umlActor", f"participant={tipo}")


ICONOS = {
    "actor": ACTOR_VIDA,
    "boundary": _icono("umlBoundary"),
    "control": _icono("umlControl"),
    "entity": _icono("umlEntity"),
}
# Cada icono de draw.io trae su propia proporción dentro de la cabecera (alto 40). Medido sobre el render real:
# boundary dibuja el círculo en el 80 % derecho del ancho, control usa 7/8 del alto, entity ~95 %.
# Con estos anchos el círculo sale redondo en los tres.
ANCHO_ICONO = {"actor": 30, "boundary": 50, "control": 35, "entity": 38}

ACTIVACION = "html=1;points=[];perimeter=orthogonalPerimeter;outlineConnect=0;fillColor=#ffffff;strokeColor=#000000;"
MSJ_SINC = "html=1;verticalAlign=bottom;endArrow=block;endFill=1;endSize=8;fontSize=11;rounded=0;labelBackgroundColor=none;"
MSJ_ASINC = "html=1;verticalAlign=bottom;endArrow=open;endSize=8;fontSize=11;rounded=0;labelBackgroundColor=none;"
MSJ_RESP = ("html=1;verticalAlign=bottom;endArrow=open;endSize=8;dashed=1;fontSize=11;rounded=0;"
            "labelBackgroundColor=none;")
TEXTO_PROPIO = "text;html=1;align=left;verticalAlign=middle;whiteSpace=nowrap;fontSize=11;"  # etiqueta a la derecha del lazo
SEPARADOR = "endArrow=none;dashed=1;html=1;rounded=0;strokeColor=#000000;"
ESTILOS = {"sinc": MSJ_SINC, "asinc": MSJ_ASINC, "resp": MSJ_RESP}

SEPARACION = 215  # px entre líneas de vida
PASO = 32         # px entre mensajes consecutivos
TIPOS = ("actor", "boundary", "control", "entity", "caja")

# Quién puede LLAMAR a quién (las respuestas están siempre permitidas). "caja" = sistema externo o almacén.
PERMITIDOS = {
    "actor": {"boundary"},
    "boundary": {"control", "actor"},
    "control": {"control", "entity", "boundary", "caja"},
    "entity": {"entity", "caja"},
    "caja": {"caja", "entity"},
}


def _texto_plano(valor: str) -> str:
    return re.sub(r"<[^>]+>", " ", valor)


class _Marco:
    """Fragmento combinado (alt, opt, loop, par...) con posición automática. Se usa con `with s.marco(...)`."""

    SANGRIA = 12  # px que se mete cada marco anidado respecto al exterior

    def __init__(self, sec, tipo, guarda):
        self.s, self.tipo, self.guarda = sec, tipo, guarda

    def _guarda(self, texto, y):
        """Dibuja la guarda donde no pise ninguna línea de vida; si no cabe en ningún hueco, con fondo blanco."""
        s = self.s
        x, ancho, fondo = s._hueco_guarda(texto, self.x, self.w)
        estilo = TEXTO + "fontSize=11;" + ("fillColor=#ffffff;labelBackgroundColor=#ffffff;" if fondo else "")
        s.d.v(f"marco-{self.num}-g{s.n}", texto, estilo, x, y, ancho, 18)

    def __enter__(self):
        s = self.s
        self.nivel = s.nivel
        s.nivel += 1
        self.x, self.w = s.x_marco + self.SANGRIA * self.nivel, s.w_marco - 2 * self.SANGRIA * self.nivel
        if self.nivel:
            s.y += 8  # un marco anidado no debe montarse sobre la pestaña del exterior
        self.y0 = s.y - 14
        s.n += 1
        self.num = s.n
        self._guarda(self.guarda, self.y0 + 4)
        s.y += 30
        return self

    def sino(self, guarda):
        """Separa la rama siguiente del fragmento (línea punteada y nueva guarda)."""
        s = self.s
        s.n += 1
        y = s.y - 6
        s.d.e(f"marco-{self.num}-s{s.n}", SEPARADOR, p_origen=(self.x, y), p_destino=(self.x + self.w, y))
        self._guarda(guarda, y + 4)
        s.y += 36

    def __exit__(self, *exc):
        s = self.s
        s.nivel -= 1
        # el fondo deja sitio para la barra de activación y para la etiqueta del mensaje siguiente
        fondo = max(s.y - 12, s.ult + 18)
        s.celdas_marco.append((self.num, self.tipo, self.x, self.y0, self.w, fondo))
        s.y = fondo + 26
        return False


class Secuencia:
    """participantes: lista de (id, nombre, tipo) o (id, nombre, "caja", estereotipo).

    tipo: "actor", "boundary" (interfaz), "control" (lógica), "entity" (dato del dominio) o "caja" con estereotipo.
    bce=True (por defecto) obliga a clasificar todo participante. Ponerlo en False solo si el usuario pide expresamente
    un diagrama sin notación BCE.
    """

    def __init__(self, d: Diagrama, participantes, alto: int | None = None, y0: int = 60, bce: bool = True) -> None:
        self.d, self.centro, self.tipo, self.y0, self.bce = d, {}, {}, y0, bce
        self.indices_vida, self.actores = {}, set()
        self.y = y0 + 100          # cursor vertical: y del próximo mensaje
        self.ult = self.y          # y del último mensaje dibujado
        self.n = 0
        self.nivel = 0
        self.celdas_marco = []
        self.margen_dcha = 0   # ensanchamiento de los marcos por mensajes a sí mismo en la última columna
        self.alto_fijo = alto
        for i, item in enumerate(participantes):
            ident, nombre, tipo = item[:3]
            estereotipo = item[3] if len(item) > 3 else None
            tipo = "actor" if tipo is True else "caja" if tipo is False else tipo
            if tipo not in TIPOS:
                raise ValueError(f"tipo de participante desconocido: {tipo!r}. Usa uno de {TIPOS}")
            if tipo == "caja" and bce and not estereotipo:
                raise ValueError(
                    f"'{nombre}': una caja sin clasificar no cumple BCE. Elige actor, boundary, control o entity, "
                    "o pasa un 4.º valor con el estereotipo, p. ej. (id, nombre, 'caja', 'base de datos').")
            centro = 115 + i * SEPARACION
            self.indices_vida[ident] = len(d.celdas)
            if tipo in ICONOS:
                w = ANCHO_ICONO[tipo]
                d.v(ident, nombre, ICONOS[tipo], centro - w / 2, y0, w, 200)
            else:
                texto = f"«{estereotipo}»<br>{nombre}" if estereotipo else nombre
                d.v(ident, texto, LINEA_VIDA, centro - 75, y0, 150, 200)
            self.centro[ident], self.tipo[ident] = centro, tipo
            if tipo == "actor":
                self.actores.add(ident)
        xs = list(self.centro.values())
        self.x_marco, self.w_marco = min(xs) - 65, max(xs) - min(xs) + 130

    # ------------------------------------------------------------ API automática
    def msg(self, desde, hacia, texto, estilo="sinc", numerar=False):
        """Mensaje en el cursor actual. estilo: 'sinc' (llamada), 'asinc' o 'resp' (respuesta). Devuelve su y."""
        y = self.y
        self.n += 1
        if desde == hacia:
            return self.yo(desde, texto)
        self._comprobar(desde, hacia, texto, estilo)
        self.mensaje(f"m{self.n}", ESTILOS[estilo], desde, hacia, y, texto)
        self.ult = y
        self.y += PASO
        return y

    def yo(self, participante, texto, alto=25):
        """Mensaje a sí mismo."""
        y = self.y
        self.n += 1
        self.propio(f"m{self.n}", participante, y, texto, alto)
        self.ult = y + alto
        self.y += alto + PASO - 8
        return y

    @contextmanager
    def activo(self, participante):
        """Barra de activación: empieza en el último mensaje (la llamada) y acaba tras el último de su bloque."""
        ini = self.ult - 12
        yield
        fin = self.ult + 14
        self.n += 1
        self.activacion(f"a{self.n}-{participante}", participante, ini, fin)

    def marco(self, tipo, guarda):
        """Fragmento combinado. Usar: `with s.marco("alt", "[condición]") as m:` y `m.sino("[otra]")`."""
        return _Marco(self, tipo, guarda)

    def espacio(self, px=PASO):
        """Salto vertical extra entre dos bloques."""
        self.y += px

    def terminar(self, margen=50):
        """Ajusta la altura de las líneas de vida y el tamaño de página; dibuja los marcos de fragmento."""
        alto = max(self.y - self.y0 + margen, 200) if not self.alto_fijo else self.alto_fijo
        for ident, i in self.indices_vida.items():
            self.d.celdas[i] = re.sub(r'(<mxGeometry [^>]*?)height="[\d.]+"', rf'\1height="{alto}"', self.d.celdas[i], count=1)
            x, y, w, _ = self.d.geo[ident]
            self.d.geo[ident] = (x, y, w, alto)
        for num, tipo, x, y0, w, y1 in self.celdas_marco:
            self.d.v(f"marco-{num}", tipo, MARCO.format(w=45), x, y0, w + max(self.margen_dcha, 0), y1 - y0)
        self.d.alto = int(self.y0 + alto + 40)
        self.d.ancho = int(max(self.d.ancho, max(self.centro.values()) + 120 + max(self.margen_dcha, 0)))

    def _hueco_guarda(self, texto, x_marco, w_marco):
        """(x, ancho, necesita_fondo) de una guarda: el primer hueco entre líneas de vida donde cabe."""
        ancho = ancho_texto(_texto_plano(texto)) + 12
        xs = sorted(self.centro.values())
        fin_pestana = x_marco + 50
        huecos = [(fin_pestana, xs[0] - 8)] + [(a + 8, b - 8) for a, b in zip(xs, xs[1:])]
        huecos.append((xs[-1] + 8, x_marco + w_marco - 4))
        for a, b in huecos:
            if b - a >= ancho:
                return a, ancho, False
        return fin_pestana + 6, ancho, True

    # ------------------------------------------------------------ comprobaciones
    def _comprobar(self, desde, hacia, texto, estilo):
        ancho_libre = abs(self.centro[hacia] - self.centro[desde]) - 24
        if ancho_texto(_texto_plano(texto)) > ancho_libre:
            print(f"AVISO: el mensaje '{texto}' (~{ancho_texto(_texto_plano(texto))} px) no cabe entre "
                  f"'{desde}' y '{hacia}' ({ancho_libre} px). Acórtalo o acerca a los participantes en el orden.")
        if self.bce and estilo != "resp":
            a, b = self.tipo[desde], self.tipo[hacia]
            if b not in PERMITIDOS[a]:
                print(f"AVISO BCE: {a} '{desde}' llama a {b} '{hacia}' ('{texto}'). "
                      f"Un {a} solo debería llamar a: {', '.join(sorted(PERMITIDOS[a]))}.")

    # ------------------------------------------------------------ API explícita (coordenadas manuales)
    def activacion(self, ident, participante, y0, y1) -> None:
        """Barra de activación del participante entre y0 e y1."""
        self.d.v(ident, "", ACTIVACION, self.centro[participante] - 5, y0, 10, y1 - y0)

    def mensaje(self, ident, estilo, desde, hacia, y, texto) -> None:
        """Mensaje horizontal en y. estilo: MSJ_SINC, MSJ_ASINC o MSJ_RESP."""
        derecha = self.centro[hacia] > self.centro[desde]
        lado_o = 0 if desde in self.actores else 5
        lado_d = 0 if hacia in self.actores else 5
        x0 = self.centro[desde] + (lado_o if derecha else -lado_o)
        x1 = self.centro[hacia] - (lado_d if derecha else -lado_d)
        self.d.e(ident, estilo + "labelBackgroundColor=#ffffff;", valor=texto, p_origen=(x0, y), p_destino=(x1, y))

    def propio(self, ident, participante, y, texto, alto=25) -> None:
        """Mensaje a sí mismo: un lazo que sale de la barra de activación y vuelve a ella. La etiqueta va a la
        derecha del lazo (no encima, donde pisaría la línea de vida) y se parte en dos líneas si no cabe."""
        cx = self.centro[participante]
        self.d.e(ident, MSJ_SINC, p_origen=(cx + 5, y), p_destino=(cx + 5, y + alto),
                 puntos=[(cx + 45, y), (cx + 45, y + alto)])
        ancho = ancho_texto(_texto_plano(texto)) + 8
        siguientes = [c for c in self.centro.values() if c > cx]
        libre = min(siguientes) - cx - 50 - 12 if siguientes else ancho
        lineas = max(1, -(-ancho // int(libre * 0.9)))
        if lineas > 2:
            print(f"AVISO: el mensaje a sí mismo '{texto}' (~{ancho} px) no cabe a la derecha de '{participante}' "
                  f"({libre} px, 2 líneas como máximo). Acórtalo o pon a su derecha un participante más lejano.")
        lineas = min(lineas, 2)
        alto_t = 16 * lineas + 2
        estilo = TEXTO_PROPIO if lineas == 1 else TEXTO_PROPIO.replace("nowrap", "wrap")
        self.d.v(f"{ident}-t", texto, estilo, cx + 50, y + (alto - alto_t) / 2, min(ancho, libre), alto_t)
        if not siguientes:  # última columna: se ensancha el marco de los fragmentos en lugar de avisar
            self.margen_dcha = max(self.margen_dcha, cx + 50 + ancho + 8 - (self.x_marco + self.w_marco))
