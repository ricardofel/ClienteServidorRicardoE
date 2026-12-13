"""Fidelidad al plan: compara cada .drawio con `arquitectura.json`, que es la ÚNICA fuente de verdad.

Un diagrama debe mostrar exactamente lo que el JSON dice que incluye: ni una forma menos, ni una de más, ni una
relación inventada o ausente, con los nombres, etiquetas y multiplicidades del JSON. Lo que no esté en el JSON no se
dibuja; si de verdad hace falta, primero se añade al JSON (y a su documento de origen) y después se dibuja.

No cambia ningún diagrama: solo lee y avisa. Se llama desde `construir.py` y también se puede ejecutar a mano:

    python fidelidad.py <carpeta_docs>            # revisa todos los .drawio de las vistas contra arquitectura.json

Niveles:
- FALLO: desviación estructural (falta o sobra una forma o una relación, tipo de relación distinto, anidamiento
  distinto del JSON). Hay que corregir el diagrama o, si el cambio es correcto, el JSON.
- AVISO: desviación de texto (nombre abreviado, etiqueta o condición ausente, puerto que el JSON no contiene).

El emparejamiento forma <-> elemento del JSON es: mismo id; si no, mismo nombre; si no, nombre muy parecido (se
avisa para que use el nombre exacto del JSON). Los diagramas de secuencia no se revisan aquí: se generan solos.
"""

from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

PARADAS = {"de", "del", "la", "el", "los", "las", "y", "en", "con", "para", "a", "un", "una", "al", "por", "o"}
ESTEREOTIPO = re.compile(r"^\s*«[^»]*»")


def _norm(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _tokens(texto: str) -> set[str]:
    return {t for t in _norm(texto).split() if len(t) > 1 and t not in PARADAS}


def _lineas(raw: str) -> list[str]:
    t = re.sub(r"<br\s*/?>|</div>|</p>|</li>", "\n", raw or "", flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("\n") if x.strip()]


def _plano(raw: str) -> str:
    return " ".join(_lineas(raw))


# ---------------------------------------------------------------------------------------------- lectura del .drawio

class Celda:
    __slots__ = ("id", "raw", "estilo", "vertice", "arista", "origen", "destino", "padre", "x", "y", "w", "h")

    def __init__(self, c: ET.Element) -> None:
        self.id = c.get("id") or ""
        self.raw = c.get("value") or ""
        self.estilo = c.get("style") or ""
        self.vertice = c.get("vertex") == "1"
        self.arista = c.get("edge") == "1"
        self.origen = c.get("source")
        self.destino = c.get("target")
        self.padre = c.get("parent") or ""
        g = c.find("mxGeometry")
        f = lambda k: float(g.get(k)) if g is not None and g.get(k) not in (None, "") else 0.0  # noqa: E731
        self.x, self.y, self.w, self.h = f("x"), f("y"), f("width"), f("height")

    @property
    def texto(self) -> str:
        return _plano(self.raw)

    @property
    def lineas(self) -> list[str]:
        return _lineas(self.raw)


def leer(ruta: Path) -> dict[str, Celda]:
    raiz = ET.parse(ruta).getroot()
    return {c.get("id") or "": Celda(c) for c in raiz.iter("mxCell")}


def _abs(celda: Celda, celdas: dict[str, Celda]) -> tuple[float, float, float, float]:
    x, y = celda.x, celda.y
    p = celdas.get(celda.padre)
    while p is not None and p.id not in ("0", "1"):
        x, y = x + p.x, y + p.y
        p = celdas.get(p.padre)
    return x, y, celda.w, celda.h


def _dentro(a: tuple, b: tuple) -> bool:
    """True si la caja a está contenida (estrictamente más pequeña) en la caja b."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax >= bx - 0.5 and ay >= by - 0.5 and ax + aw <= bx + bw + 0.5 and ay + ah <= by + bh + 0.5 \
        and aw * ah < bw * bh


# ---------------------------------------------------------------------------------------------- emparejamiento

def _emparejar(formas: list[Celda], elementos: list[dict], nombre_forma, nombre_elem, aviso: list[str],
               tipo: str, id_elem="id", alternos=None) -> tuple[dict[str, str], list[dict], list[Celda]]:
    """Asocia formas con elementos del JSON. Devuelve (forma.id -> id del elemento, elementos sin forma, formas sobrantes).

    1) mismo id  2) mismo nombre  3) nombre muy parecido (con aviso: hay que usar el nombre exacto del JSON)."""
    mapa: dict[str, str] = {}
    libres_f = list(formas)
    libres_e = list(elementos)

    def quitar(f: Celda, e: dict) -> None:
        libres_f.remove(f)
        libres_e.remove(e)
        mapa[f.id] = e[id_elem]

    for f in list(libres_f):
        for e in list(libres_e):
            if f.id == e[id_elem]:
                quitar(f, e)
                break
    def nombres(f: Celda) -> list[str]:
        return [nombre_forma(f)] + (alternos(f) if alternos else [])

    for f in list(libres_f):
        nfs = {_norm(x) for x in nombres(f)}
        cand = [e for e in libres_e if _norm(nombre_elem(e)) in nfs]
        if len(cand) == 1:
            quitar(f, cand[0])
    pares = []
    for f in libres_f:
        tf = _tokens(nombres(f)[-1])
        for e in libres_e:
            te = _tokens(nombre_elem(e))
            if not tf or not te:
                continue
            puntos = len(tf & te) / min(len(tf), len(te))
            if puntos >= 0.5:
                pares.append((puntos, f, e))
    pares.sort(key=lambda p: -p[0])
    for puntos, f, e in pares:
        if f not in libres_f or e not in libres_e:
            continue
        rivales = [p for p in pares if p[0] >= puntos and ((p[1] is f) != (p[2] is e))
                   and p[1] in libres_f and p[2] in libres_e]
        if rivales:
            continue
        quitar(f, e)
    # avisos de nombre
    for f in formas:
        eid = mapa.get(f.id)
        if eid is None:
            continue
        e = next(x for x in elementos if x[id_elem] == eid)
        if _norm(nombre_elem(e)) not in {_norm(x) for x in nombres(f)}:
            aviso.append(f"AVISO {tipo} '{nombres(f)[-1]}' no usa el nombre del JSON: '{nombre_elem(e)}'")
    return mapa, libres_e, libres_f


def _elemento_de(celda_id: str | None, mapa: dict[str, str], celdas: dict[str, Celda]) -> str | None:
    """Sube por los padres hasta encontrar una forma emparejada."""
    actual = celdas.get(celda_id or "")
    while actual is not None and actual.id not in ("0", "1", ""):
        if actual.id in mapa:
            return mapa[actual.id]
        actual = celdas.get(actual.padre)
    return None


def _toca_sobrante(arista: Celda, sobran_ids: set[str], celdas: dict[str, Celda]) -> bool:
    """True si un extremo de la línea es una forma que ya se ha señalado como sobrante (evita repetir el aviso)."""
    for extremo in (arista.origen, arista.destino):
        actual = celdas.get(extremo or "")
        while actual is not None and actual.id not in ("0", "1", ""):
            if actual.id in sobran_ids:
                return True
            actual = celdas.get(actual.padre)
    return False


def _comparar_aristas(informe: list[str], tipo_rel: str, esperadas: Counter, dibujadas: Counter, nombre) -> None:
    for clave, n in (esperadas - dibujadas).items():
        informe.append(f"FALLO falta {tipo_rel} del JSON: {nombre(clave)}" + (f" (x{n})" if n > 1 else ""))
    for clave, n in (dibujadas - esperadas).items():
        informe.append(f"FALLO sobra {tipo_rel} que el JSON no tiene: {nombre(clave)}" + (f" (x{n})" if n > 1 else ""))


def _texto_en_json(datos: dict) -> str:
    return json.dumps(datos, ensure_ascii=False)


def _puertos(formas: list[Celda], datos: dict, informe: list[str]) -> None:
    ya = _texto_en_json(datos)
    for f in formas:
        for p in re.findall(r"(?<![\w.])(:\d{2,5})(?!\d)", f.texto):
            if p not in ya:
                informe.append(f"AVISO puerto '{p}' en '{f.texto[:50]}' no aparece en arquitectura.json: añádelo al JSON "
                               "(nombre del nodo o protocolo del enlace) o quítalo del diagrama")


def _solo_formas(celdas: dict[str, Celda]) -> list[Celda]:
    """Vértices con texto que no son el título ni el subtítulo."""
    return [c for c in celdas.values() if c.vertice and c.id not in ("titulo", "subtitulo", "0", "1")]


# ---------------------------------------------------------------------------------------------- casos de uso

def _casos_uso(celdas, datos, incluye, informe) -> None:
    cus = {c["id"]: c for c in datos.get("casos_uso", [])}
    actores = {a["id"]: a for a in datos.get("actores", [])}
    ids = [i for i in (incluye if incluye is not None else list(cus)) if i in cus]
    formas = _solo_formas(celdas)
    f_cu = [f for f in formas if "ellipse" in f.estilo and f.texto]
    f_ac = [f for f in formas if "umlActor" in f.estilo or "shape=actor" in f.estilo]

    def cod(f: Celda) -> str:
        return " ".join(_norm(f.texto).split()[:2])

    def nombre_cu(f: Celda) -> str:
        return " ".join(f.lineas[1:]) if len(f.lineas) > 1 else f.texto

    esp_cu = [cus[i] for i in ids]
    mapa_cu: dict[str, str] = {}
    sobran_cu: list[Celda] = []
    libres = list(esp_cu)
    for f in f_cu:
        e = next((x for x in libres if _norm(x["id"]).split() == cod(f).split()), None)
        if e is None:
            sobran_cu.append(f)
        else:
            libres.remove(e)
            mapa_cu[f.id] = e["id"]
            nd, ne = _norm(nombre_cu(f)), _norm(e["nombre"])
            es_nota = nd.startswith(ne + " ") and nombre_cu(f).rstrip().endswith(")") and "(" in nombre_cu(f)[len(e["nombre"]) - 1:]
            if nd != ne and not es_nota:
                informe.append(f"AVISO {e['id']} se llama '{nombre_cu(f)}' y el JSON dice '{e['nombre']}'")
    for e in libres:
        informe.append(f"FALLO falta el caso de uso {e['id']} '{e['nombre']}'")
    for f in sobran_cu:
        informe.append(f"FALLO sobra el caso de uso '{f.texto[:40]}': no está en el JSON o no pertenece a este diagrama")

    ids_actores = []
    for i in ids:
        for a in cus[i].get("actores", []):
            if a in actores and a not in ids_actores:
                ids_actores.append(a)
    mapa_ac, sin_forma, sobran = _emparejar(f_ac, [actores[a] for a in ids_actores], lambda f: ESTEREOTIPO.sub("", f.texto).strip(),
                                            lambda e: e["nombre"], informe, "actor")
    for e in sin_forma:
        informe.append(f"FALLO falta el actor '{e['nombre']}'")
    for f in sobran:
        informe.append(f"FALLO sobra el actor '{f.texto}': ningún caso de uso de este diagrama lo usa en el JSON")

    esperadas: Counter = Counter()
    for i in ids:
        for a in cus[i].get("actores", []):
            esperadas[("asoc", a, i)] += 1
        for o in cus[i].get("incluye", []) or []:
            if o in ids:
                esperadas[("include", i, o)] += 1
        ext = cus[i].get("extiende")
        if ext and ext.get("caso") in ids:
            esperadas[("extend", i, ext["caso"])] += 1
        if cus[i].get("especializa") in ids:
            esperadas[("especializa", i, cus[i]["especializa"])] += 1
    mapa = {**mapa_cu, **mapa_ac}
    notas = {f.id for f in formas if "shape=note" in f.estilo}
    texto_notas = " ".join(_norm(f.texto) for f in formas if f.id in notas)
    dibujadas: Counter = Counter()
    etiqueta: dict[tuple, str] = {}
    for c in celdas.values():
        if not c.arista or c.origen in notas or c.destino in notas:
            continue
        o, d = _elemento_de(c.origen, mapa, celdas), _elemento_de(c.destino, mapa, celdas)
        if o is None or d is None:
            if _toca_sobrante(c, {f.id for f in sobran_cu} | {f.id for f in sobran}, celdas):
                continue
            informe.append(f"FALLO hay una línea '{c.id}' con un extremo que no es un caso de uso ni un actor del JSON")
            continue
        t = _norm(c.texto)
        if "include" in t:
            clave = ("include", o, d)
        elif "extend" in t:
            clave = ("extend", o, d)
        elif _tipo_de_arista(c.estilo) == "herencia":
            clave = ("especializa", o, d)
        else:
            clave = ("asoc", o, d) if o in actores else ("asoc", d, o)
        dibujadas[clave] += 1
        etiqueta[clave] = c.texto
    _comparar_aristas(informe, "relación", esperadas, dibujadas, lambda k: f"{k[0]} {k[1]} -> {k[2]}")
    for i in ids:
        ext = cus[i].get("extiende")
        if ext and ext.get("condicion") and ("extend", i, ext["caso"]) in etiqueta:
            visible = _norm(etiqueta[("extend", i, ext["caso"])]) + " " + texto_notas
            if _norm(ext["condicion"]) not in visible:
                informe.append(f"AVISO el «extend» de {i} a {ext['caso']} no muestra la condición del JSON: "
                               f"'{ext['condicion']}'")


# ---------------------------------------------------------------------------------------------- clases

def _atributo_estilo(estilo: str, clave: str) -> str:
    for trozo in estilo.split(";"):
        k, _, v = trozo.partition("=")
        if k == clave:
            return v
    return ""


def _tipo_de_arista(estilo: str) -> str:
    """Tipo UML de una relación de clases a partir del estilo de la flecha (rombo lleno/hueco, triángulo, trazo)."""
    for lado in ("end", "start"):
        punta = _atributo_estilo(estilo, f"{lado}Arrow")
        if "diamond" in punta:
            return "composicion" if _atributo_estilo(estilo, f"{lado}Fill") == "1" else "agregacion"
        if punta in ("block", "classic", "triangle") and _atributo_estilo(estilo, f"{lado}Fill") == "0":
            return "herencia"
    if _atributo_estilo(estilo, "dashed") == "1":
        return "dependencia"
    return "asociacion"


def _nombre_clase(f: Celda) -> str:
    linea = [x for x in f.lineas if not x.startswith("«")]
    nombre = linea[0] if linea else f.texto
    return re.sub(r"\s*\(de [^)]*\)\s*$", "", nombre).strip()


def _clases(celdas, datos, incluye, informe) -> None:
    clases = {c["id"]: c for c in datos.get("clases", [])}
    ids = [i for i in (incluye if incluye is not None else list(clases)) if i in clases]
    f_cl = [f for f in _solo_formas(celdas) if "swimlane" in f.estilo]
    mapa, sin_forma, sobran = _emparejar(f_cl, [clases[i] for i in ids], _nombre_clase, lambda e: e["nombre"],
                                         informe, "clase")
    for e in sin_forma:
        informe.append(f"FALLO falta la clase '{e['nombre']}'")
    for f in sobran:
        informe.append(f"FALLO sobra la clase '{_nombre_clase(f)}': no está en el JSON o no pertenece a este diagrama")
    # atributos y operaciones
    for f in f_cl:
        cid = mapa.get(f.id)
        if cid is None:
            continue
        hijos = [c for c in celdas.values() if c.padre == f.id]
        lineas = {_norm(x) for h in hijos for x in h.lineas}
        todo = {_norm(x) for x in f.lineas} | lineas
        c = clases[cid]
        for etiqueta in ("atributos", "operaciones"):
            for a in c.get(etiqueta, []) or []:
                if _norm(a) not in todo:
                    informe.append(f"FALLO '{c['nombre']}' no muestra {etiqueta[:-2]}{'o' if etiqueta == 'atributos' else 'ón'} "
                                   f"del JSON: '{a}'")
        total = len(c.get("atributos", []) or []) + len(c.get("operaciones", []) or [])
        mostrados = len([x for h in hijos for x in h.lineas if x.strip()])
        if mostrados > total:
            informe.append(f"AVISO '{c['nombre']}' muestra más líneas de atributos u operaciones ({mostrados}) que el JSON ({total})")
    esperadas: Counter = Counter()
    rels = [r for r in datos.get("relaciones", []) if r["de"] in ids and r["a"] in ids]
    for r in rels:
        esperadas[(r["de"], r["a"])] += 1
    dibujadas: Counter = Counter()
    aristas: dict[tuple, list[Celda]] = {}
    for c in celdas.values():
        if not c.arista:
            continue
        o, d = _elemento_de(c.origen, mapa, celdas), _elemento_de(c.destino, mapa, celdas)
        if o is None or d is None:
            if _toca_sobrante(c, {f.id for f in sobran}, celdas):
                continue
            informe.append(f"FALLO hay una relación '{c.id}' con un extremo que no es una clase del JSON")
            continue
        if not any(r["de"] == o and r["a"] == d for r in rels) and any(r["de"] == d and r["a"] == o for r in rels):
            o, d = d, o
        dibujadas[(o, d)] += 1
        aristas.setdefault((o, d), []).append(c)
    _comparar_aristas(informe, "relación", esperadas, dibujadas, lambda k: f"{k[0]} -> {k[1]}")
    for r in rels:
        for c in aristas.get((r["de"], r["a"]), [])[:1]:
            dibujado = _tipo_de_arista(c.estilo)
            if dibujado != r.get("tipo"):
                informe.append(f"FALLO la relación {r['de']} -> {r['a']} es '{r.get('tipo')}' en el JSON y el dibujo "
                               f"la muestra como '{dibujado}'")
            if _norm(c.texto) != _norm(r.get("nombre", "")):
                informe.append(f"AVISO la relación {r['de']} -> {r['a']} se rotula '{c.texto}' y el JSON dice '{r.get('nombre', '')}'")
            hijas = {_norm(h.texto) for h in celdas.values() if h.padre == c.id}
            lugares = hijas | {_norm(c.estilo)}
            for m in (r.get("mult_de"), r.get("mult_a")):
                if m and _norm(m) not in lugares:
                    informe.append(f"AVISO la relación {r['de']} -> {r['a']} no muestra la multiplicidad '{m}' del JSON")


# ---------------------------------------------------------------------------------------------- estados

def _etiqueta_transicion(t: dict) -> str:
    s = t.get("evento", "") or ""
    if t.get("guarda"):
        s += f" [{t['guarda']}]"
    if t.get("accion"):
        s += f" / {t['accion']}"
    return s.strip()


def _estados(celdas, datos, incluye, informe) -> None:
    defs = {e["id"]: e for e in datos.get("estados", [])}
    ids = [i for i in (incluye if incluye is not None else list(defs)) if i in defs]
    for ident in ids:
        e = defs[ident]
        formas = [f for f in _solo_formas(celdas) if f.texto]
        marcas = [f for f in _solo_formas(celdas) if not f.texto and "ellipse" in f.estilo]
        elems = [{"id": n, "nombre": n} for n in e["estados"]]
        mapa, sin_forma, sobran = _emparejar(formas, elems, lambda f: f.texto, lambda x: x["nombre"], informe, "estado")
        for x in sin_forma:
            informe.append(f"FALLO falta el estado '{x['nombre']}'")
        for f in sobran:
            informe.append(f"FALLO sobra el estado '{f.texto}': no está en el JSON")
        esperadas: Counter = Counter()
        for t in e.get("transiciones", []):
            esperadas[(t["de"], t["a"], _norm(_etiqueta_transicion(t)))] += 1
        esperadas[("(inicio)", e["inicial"], "")] += 1
        for fin in e.get("finales", []):
            esperadas[(fin, "(fin)", "")] += 1
        ids_marcas = {m.id for m in marcas}
        dibujadas: Counter = Counter()
        for c in celdas.values():
            if not c.arista:
                continue
            o = "(inicio)" if c.origen in ids_marcas else _elemento_de(c.origen, mapa, celdas)
            d = "(fin)" if c.destino in ids_marcas else _elemento_de(c.destino, mapa, celdas)
            if o is None or d is None:
                if _toca_sobrante(c, {f.id for f in sobran}, celdas):
                    continue
                informe.append(f"FALLO hay una transición '{c.id}' con un extremo que no es un estado del JSON")
                continue
            dibujadas[(o, d, "" if "(inicio)" in (o, d) or "(fin)" in (o, d) else _norm(c.texto))] += 1
        _comparar_aristas(informe, "transición", esperadas, dibujadas,
                          lambda k: f"{k[0]} -> {k[1]}" + (f" [{k[2]}]" if k[2] else ""))


# ---------------------------------------------------------------------------------------------- actividades

def _actividades(celdas, datos, incluye, informe) -> None:
    procs = {p["id"]: p for p in datos.get("procesos", [])}
    ids = [i for i in (incluye if incluye is not None else list(procs)) if i in procs]
    for ident in ids:
        p = procs[ident]
        carriles = [c for c in _solo_formas(celdas) if "swimlane" in c.estilo]
        nombres = Counter(_norm(c.texto) for c in carriles)
        for car in p.get("carriles", []):
            if _norm(car) not in nombres:
                informe.append(f"FALLO falta el carril '{car}'")
        for c in carriles:
            if _norm(c.texto) not in {_norm(x) for x in p.get("carriles", [])}:
                informe.append(f"FALLO sobra el carril '{c.texto}': no está en el JSON")
        orden = [_norm(x) for x in p.get("carriles", [])]
        pos = [orden.index(_norm(c.texto)) for c in sorted(carriles, key=lambda c: (c.x, c.y)) if _norm(c.texto) in orden]
        if pos != sorted(pos):
            informe.append("AVISO los carriles no siguen el orden del JSON")
        formas = [f for f in _solo_formas(celdas) if "swimlane" not in f.estilo and f.texto]
        marcas = [f for f in _solo_formas(celdas) if not f.texto and "swimlane" not in f.estilo]

        def tipo_marca(m: Celda) -> str:
            if "endState" in m.estilo:
                return "fin"
            if "sumEllipse" in m.estilo:
                return "fin_flujo"
            return "inicio" if "ellipse" in m.estilo else "barra"

        nodos = [n for n in p["nodos"] if n.get("nombre")]
        mapa, sin_forma, sobran = _emparejar(formas, nodos, lambda f: f.texto, lambda n: n["nombre"], informe, "nodo")
        for n in sin_forma:
            informe.append(f"FALLO falta el nodo '{n['nombre']}' ({n['tipo']})")
        for f in sobran:
            informe.append(f"FALLO sobra la forma '{f.texto[:40]}': no está en el JSON")
        for f in formas:
            nid = mapa.get(f.id)
            if nid is None:
                continue
            n = next(x for x in nodos if x["id"] == nid)
            padre = celdas.get(f.padre)
            if padre is not None and "swimlane" in padre.estilo and _norm(padre.texto) != _norm(n.get("carril", "")):
                informe.append(f"FALLO '{n['nombre']}' está en el carril '{padre.texto}' y el JSON dice '{n.get('carril')}'")
        # nodos sin nombre (inicio, fin, fin de flujo, barras): se cuentan por tipo
        clave_tipo = {"inicio": "inicio", "fin": "fin", "fin_flujo": "fin_flujo", "fork": "barra", "join": "barra"}
        esp_marcas = Counter(clave_tipo[n["tipo"]] for n in p["nodos"] if not n.get("nombre") and n["tipo"] in clave_tipo)
        dib_marcas = Counter(tipo_marca(m) for m in marcas)
        etiquetas = {"inicio": "inicial(es)", "fin": "final(es) de actividad", "fin_flujo": "final(es) de flujo",
                     "barra": "barra(s) de bifurcación o unión"}
        for t in etiquetas:
            if esp_marcas[t] != dib_marcas[t]:
                informe.append(f"FALLO el diagrama dibuja {dib_marcas[t]} nodo(s) {etiquetas[t]} y el JSON tiene {esp_marcas[t]}")
        tipo_de_marca = {m.id: tipo_marca(m) for m in marcas}
        tipo_nodo = {n["id"]: n["tipo"] for n in p["nodos"]}

        def clave_json(i: str) -> str:
            return i if i not in tipo_nodo or tipo_nodo[i] not in clave_tipo else clave_tipo[tipo_nodo[i]]

        esperadas = Counter((clave_json(f["de"]), clave_json(f["a"]), _norm(f.get("guarda", ""))) for f in p["flujos"])
        dibujadas: Counter = Counter()
        for c in celdas.values():
            if not c.arista:
                continue

            def extremo(cid):
                if cid in tipo_de_marca:
                    return tipo_de_marca[cid]
                return _elemento_de(cid, mapa, celdas)
            o, d = extremo(c.origen), extremo(c.destino)
            if o is None or d is None:
                if _toca_sobrante(c, {f.id for f in sobran}, celdas):
                    continue
                informe.append(f"FALLO hay un flujo '{c.id}' con un extremo que no es un nodo del JSON")
                continue
            dibujadas[(o, d, _norm(c.texto))] += 1
        _comparar_aristas(informe, "flujo", esperadas, dibujadas,
                          lambda k: f"{k[0]} -> {k[1]}" + (f" {k[2]}" if k[2] else ""))


# ---------------------------------------------------------------------------------------------- componentes

def _nombre_estereotipada(f: Celda) -> str:
    resto = [x for x in f.lineas if not ESTEREOTIPO.match(x)]
    if resto and len(f.lineas) > 1:
        return resto[0]
    return ESTEREOTIPO.sub("", f.texto).strip()


def _componentes(celdas, datos, incluye, informe) -> None:
    comps = {c["id"]: c for c in datos.get("componentes", [])}
    ids = [i for i in (incluye if incluye is not None else list(comps)) if i in comps]
    formas = [f for f in _solo_formas(celdas) if ESTEREOTIPO.match(f.texto)]
    mapa, sin_forma, sobran = _emparejar(formas, [comps[i] for i in ids], _nombre_estereotipada,
                                         lambda e: e["nombre"], informe, "componente")
    for e in sin_forma:
        informe.append(f"FALLO falta el componente '{e['nombre']}'")
    for f in sobran:
        informe.append(f"FALLO sobra el componente '{_nombre_estereotipada(f)}': no está en el JSON o no pertenece a este diagrama")
    for f in formas:
        cid = mapa.get(f.id)
        if cid and comps[cid].get("detalle") and _norm(comps[cid]["detalle"]) not in _norm(f.texto):
            informe.append(f"AVISO '{comps[cid]['nombre']}' no muestra su detalle del JSON: '{comps[cid]['detalle']}'")
    deps = [d for d in datos.get("dependencias", []) if d["de"] in ids and d["a"] in ids]
    esperadas = Counter((d["de"], d["a"]) for d in deps)
    dibujadas: Counter = Counter()
    rotulo: dict[tuple, str | None] = {}
    # interfaces "piruleta": un círculo vacío al que el proveedor llega con un trazo liso y el consumidor con un
    # semicírculo; equivale a una dependencia consumidor -> proveedor
    circulos = {f.id for f in _solo_formas(celdas) if "ellipse" in f.estilo and not f.texto.strip() and f.id not in mapa}
    proveedor: dict[str, str] = {}
    consumos: list[tuple[str, str, Celda]] = []
    for c in celdas.values():
        if not c.arista:
            continue
        extremos = (c.origen, c.destino)
        if not any(x in circulos for x in extremos):
            continue
        otro = c.destino if c.origen in circulos else c.origen
        circulo = c.origen if c.origen in circulos else c.destino
        e = _elemento_de(otro, mapa, celdas)
        if e is None:
            informe.append(f"FALLO hay una interfaz '{circulo}' unida a algo que no es un componente del JSON")
        elif "halfCircle" in c.estilo or _atributo_estilo(c.estilo, "endArrow") not in ("none", ""):
            consumos.append((e, circulo, c))
        else:
            proveedor[circulo] = e
    for consumidor, circulo, _ in consumos:
        if circulo in proveedor:
            dibujadas[(consumidor, proveedor[circulo])] += 1
            rotulo[(consumidor, proveedor[circulo])] = None
        else:
            informe.append(f"FALLO una interfaz usada por '{comps[consumidor]['nombre']}' no tiene proveedor dibujado")
    for c in celdas.values():
        if not c.arista or c.origen in circulos or c.destino in circulos:
            continue
        o, d = _elemento_de(c.origen, mapa, celdas), _elemento_de(c.destino, mapa, celdas)
        if o is None or d is None:
            if _toca_sobrante(c, {f.id for f in sobran}, celdas):
                continue
            informe.append(f"FALLO hay una dependencia '{c.id}' con un extremo que no es un componente del JSON")
            continue
        dibujadas[(o, d)] += 1
        rotulo[(o, d)] = c.texto
    _comparar_aristas(informe, "dependencia", esperadas, dibujadas,
                      lambda k: f"{comps[k[0]]['nombre']} -> {comps[k[1]]['nombre']}")
    for d in deps:
        k = (d["de"], d["a"])
        if rotulo.get(k) is None:
            continue
        validos = {_norm(d["interfaz"])} if d.get("interfaz") else {"", _norm("«usa»"), _norm("«use»")}
        if _norm(rotulo[k]) not in validos:
            esperado = d.get("interfaz") or "«usa»"
            informe.append(f"AVISO la dependencia {comps[d['de']]['nombre']} -> {comps[d['a']]['nombre']} se rotula "
                           f"'{rotulo[k]}' y el JSON dice '{esperado}' (usa 'interfaz' en el JSON para otro rótulo)")


# ---------------------------------------------------------------------------------------------- despliegue

def _lineas_nodo(f: Celda) -> list[str]:
    """Líneas del nodo sin el estereotipo inicial ni los puertos (':8000')."""
    lin = list(f.lineas)
    if lin:
        lin[0] = ESTEREOTIPO.sub("", lin[0]).strip()
    lin = [re.sub(r"\s+", " ", re.sub(r"(?<![\w.]):\d{2,5}(?!\d)", "", x)).strip() for x in lin]
    return [x for x in lin if x]


def _sin_puerto(texto: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"(?<![\w.]):\d{2,5}(?!\d)", "", texto)).strip()


def _es_artefacto(f: Celda) -> bool:
    m = ESTEREOTIPO.match(f.texto)
    return bool(m) and _norm(m.group(0)).strip("«» ") in ("artefacto", "artifact")


def _nombre_nodo(f: Celda) -> str:
    lin = _lineas_nodo(f)
    return lin[0] if lin else ""


def _alternos_nodo(f: Celda) -> list[str]:
    primera = _nombre_nodo(f)
    return [primera.split(" · ")[0].strip()] if " · " in primera else []


def _despliegue(celdas, datos, incluye, informe) -> None:
    desp = datos.get("despliegue", {})
    nodos = {n["id"]: n for n in desp.get("nodos", [])}
    comps = {c["id"]: c for c in datos.get("componentes", [])}
    ids = [i for i in (incluye if incluye is not None else list(nodos)) if i in nodos]
    todas = [f for f in _solo_formas(celdas) if ESTEREOTIPO.match(f.texto)]
    artefactos = [f for f in todas if _es_artefacto(f)]
    formas = [f for f in todas if not _es_artefacto(f)]
    mapa, sin_forma, sobran = _emparejar(formas, [nodos[i] for i in ids], _nombre_nodo,
                                         lambda e: _sin_puerto(e["nombre"]), informe, "nodo", alternos=_alternos_nodo)
    for e in sin_forma:
        informe.append(f"FALLO falta el nodo '{e['nombre']}' ({e.get('estereotipo', '')})")
    for f in sobran:
        informe.append(f"FALLO sobra el nodo '{_nombre_nodo(f)}': no está en el JSON o no pertenece a este diagrama")
    por_elem = {mapa[f.id]: f for f in formas if f.id in mapa}
    for eid, f in por_elem.items():
        est = nodos[eid].get("estereotipo", "")
        m = ESTEREOTIPO.match(f.texto)
        if est and m and _norm(m.group(0)) != _norm(est):
            informe.append(f"AVISO '{nodos[eid]['nombre']}' es «{m.group(0).strip('«» ')}» y el JSON dice «{est}»")
        caja_n = _abs(f, celdas)
        propios = [x for x in artefactos if _dentro(_abs(x, celdas), caja_n)]
        textos_art = " ".join(_norm(_nombre_estereotipada(x)) for x in propios)
        for a in nodos[eid].get("artefactos", []) or []:
            if _norm(a) not in _norm(f.texto) and _norm(a) not in textos_art:
                informe.append(f"AVISO '{nodos[eid]['nombre']}' no muestra su artefacto del JSON: '{a}'")
        for x in propios:
            if _norm(_nombre_estereotipada(x)) not in {_norm(a) for a in nodos[eid].get("artefactos", []) or []}:
                informe.append(f"AVISO '{nodos[eid]['nombre']}' muestra el artefacto '{_nombre_estereotipada(x)}', "
                               "que no está en el JSON para ese nodo")
        lin = _lineas_nodo(f)
        primera = lin[0] if lin else ""
        sobrantes = lin[1:]
        if _norm(primera) != _norm(_sin_puerto(nodos[eid]["nombre"])) and " · " in primera:
            sobrantes = primera.split(" · ")[1:] + sobrantes
        permitidos = {_norm(a) for a in nodos[eid].get("artefactos", []) or []}
        permitidos |= {_norm(comps[c]["nombre"]) for c in nodos[eid].get("componentes", []) or [] if c in comps}
        for linea in sobrantes:
            for parte in linea.split(" · "):
                if parte.strip() and _norm(parte) not in permitidos:
                    informe.append(f"AVISO '{nodos[eid]['nombre']}' muestra '{parte.strip()}', que no es un artefacto ni un "
                                   "componente de ese nodo en el JSON")
    # anidamiento
    cajas = {eid: _abs(f, celdas) for eid, f in por_elem.items()}

    def ancestros(eid: str) -> list[str]:
        cadena, actual = [], nodos[eid].get("en")
        while actual:
            cadena.append(actual)
            actual = nodos.get(actual, {}).get("en")
        return cadena
    for eid, caja in cajas.items():
        for otro, caja_o in cajas.items():
            if otro == eid:
                continue
            if _dentro(caja, caja_o) and otro not in ancestros(eid):
                informe.append(f"FALLO '{nodos[eid]['nombre']}' está dibujado dentro de '{nodos[otro]['nombre']}' "
                               f"pero el JSON lo pone {('en ' + nodos[nodos[eid]['en']]['nombre']) if nodos[eid].get('en') in nodos else 'fuera de cualquier nodo'}")
        padre = nodos[eid].get("en")
        if padre in cajas and not _dentro(caja, cajas[padre]):
            informe.append(f"FALLO '{nodos[eid]['nombre']}' debe estar dentro de '{nodos[padre]['nombre']}' según el JSON")
    enlaces = [e for e in desp.get("enlaces", []) if e["de"] in ids and e["a"] in ids]
    esperadas = Counter(frozenset((e["de"], e["a"])) if e["de"] != e["a"] else frozenset((e["de"],)) for e in enlaces)
    dibujadas: Counter = Counter()
    rotulo: dict[frozenset, str] = {}
    for c in celdas.values():
        if not c.arista:
            continue
        o, d = _elemento_de(c.origen, mapa, celdas), _elemento_de(c.destino, mapa, celdas)
        if o is None or d is None:
            if _toca_sobrante(c, {f.id for f in sobran}, celdas):
                continue
            informe.append(f"FALLO hay un enlace '{c.id}' con un extremo que no es un nodo del JSON")
            continue
        k = frozenset((o, d))
        dibujadas[k] += 1
        rotulo[k] = c.texto
    _comparar_aristas(informe, "enlace", esperadas, dibujadas,
                      lambda k: " <-> ".join(nodos[i]["nombre"] for i in sorted(k)))
    for e in enlaces:
        k = frozenset((e["de"], e["a"]))
        if k in rotulo and _norm(rotulo[k]) != _norm(e.get("protocolo", "")):
            informe.append(f"AVISO el enlace {nodos[e['de']]['nombre']} -> {nodos[e['a']]['nombre']} se rotula "
                           f"'{rotulo[k]}' y el JSON dice '{e.get('protocolo', '')}'")
    _puertos(formas, datos, informe)


# ---------------------------------------------------------------------------------------------- entrada

TIPOS = {"clases": _clases, "casos de uso": _casos_uso, "estados": _estados, "actividades": _actividades,
         "componentes": _componentes, "despliegue": _despliegue}
JSON_TIPO = {"clases": "clases", "casos_uso": "casos de uso", "estados": "estados", "actividades": "actividades",
             "componentes": "componentes", "despliegue": "despliegue"}


def _tipo_y_nombre(celdas: dict[str, Celda]) -> tuple[str | None, str]:
    sub = _norm(celdas["subtitulo"].texto) if "subtitulo" in celdas else ""
    tit = celdas["titulo"].texto if "titulo" in celdas else ""
    tipo = None
    for t in ("casos de uso", "clases", "estados", "actividades", "componentes", "despliegue", "secuencia"):
        if f"diagrama de {t}" in sub:
            tipo = t
            break
    nombre = tit.split(": ", 1)[1] if ": " in tit else tit
    return tipo, nombre


def entrada_del_plan(datos: dict, tipo: str, nombre: str) -> dict | None:
    """Busca en `diagramas` la entrada de este tipo cuyo nombre abre el título del diagrama (coincidencia exacta)."""
    nn = _norm(nombre)
    mejor = None
    for d in datos.get("diagramas", []):
        if JSON_TIPO.get(d.get("tipo")) != tipo:
            continue
        nd = _norm(d.get("nombre", ""))
        if nd and (nn == nd or nn.startswith(nd + " ")) and (mejor is None or len(nd) > len(_norm(mejor["nombre"]))):
            mejor = d
    return mejor


def asignar_plan(datos: dict, archivos: list[Path]) -> dict[Path, dict | None]:
    """Empareja cada .drawio con su entrada de `diagramas`.

    Primero por título (exacto); lo que quede, con un título libre, se empareja con las entradas del mismo tipo que
    ningún otro archivo reclamó: si queda una sola, es esa; si quedan varias, la de más palabras en común con el título."""
    info = {f: _tipo_y_nombre(leer(f)) for f in archivos}
    res: dict[Path, dict | None] = {}
    usadas: set[int] = set()
    for f, (tipo, nombre) in info.items():
        res[f] = entrada_del_plan(datos, tipo, nombre) if tipo and tipo != "secuencia" else None
        if res[f] is not None:
            usadas.add(id(res[f]))
    for f, (tipo, nombre) in info.items():
        if res[f] is not None or not tipo or tipo == "secuencia":
            continue
        libres = [d for d in datos.get("diagramas", []) if JSON_TIPO.get(d.get("tipo")) == tipo and id(d) not in usadas]
        elegida = None
        if len(libres) == 1:
            elegida = libres[0]
        elif libres:
            tn = _tokens(nombre)
            pts = sorted(((len(tn & _tokens(d.get("nombre", ""))), i) for i, d in enumerate(libres)), reverse=True)
            if pts[0][0] > 0 and (len(pts) == 1 or pts[0][0] > pts[1][0]):
                elegida = libres[pts[0][1]]
        if elegida is not None:
            res[f] = elegida
            usadas.add(id(elegida))
    return res


def revisar(ruta: Path, datos: dict, entrada: dict | None = None) -> tuple[list[str], str]:
    """Devuelve (líneas 'FALLO ...'/'AVISO ...', estado) para un .drawio. estado: 'revisado', 'secuencia' o 'sin plan'.

    `entrada` es la entrada de `diagramas` que le corresponde (ver asignar_plan); si no se da, se busca por título."""
    celdas = leer(ruta)
    tipo, nombre = _tipo_y_nombre(celdas)
    if tipo == "secuencia":
        return [], "secuencia"
    if tipo is None:
        return [], "sin plan"
    if entrada is None:
        entrada = entrada_del_plan(datos, tipo, nombre)
    if entrada is None:
        return [], "sin plan"
    informe: list[str] = []
    TIPOS[tipo](celdas, datos, entrada.get("incluye"), informe)
    vistos, unico = set(), []
    for linea in informe:  # sin repetidos, en orden
        if linea not in vistos:
            vistos.add(linea)
            unico.append(linea)
    unico.sort(key=lambda s: 0 if s.startswith("FALLO") else 1)
    return unico, "revisado"


def planificados_sin_archivo(datos: dict, archivos: list[Path], asignado: dict[Path, dict | None] | None = None) -> list[str]:
    """Entradas de `diagramas` para las que no existe ningún .drawio."""
    asignado = asignado if asignado is not None else asignar_plan(datos, archivos)
    hechos = {id(e) for e in asignado.values() if e is not None}
    return [f"{d.get('tipo')}: {d.get('nombre')}" for d in datos.get("diagramas", []) if id(d) not in hechos]


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) != 2:
        print(__doc__)
        return 2
    docs = Path(argv[1])
    datos = json.loads((docs / "arquitectura.json").read_text(encoding="utf-8"))
    archivos = [f for v in sorted(p for p in docs.iterdir() if p.is_dir() and p.name[:2].isdigit())
                for f in sorted(v.glob("*.drawio"))]
    fallos = 0
    asignado = asignar_plan(datos, archivos)
    for f in archivos:
        lineas, estado = revisar(f, datos, asignado[f])
        rel = f.relative_to(docs)
        if estado == "sin plan":
            print(f"AVISO fidelidad {rel}\n   - no encuentro su entrada en 'diagramas' del JSON: no puedo verificar su fidelidad")
        elif lineas:
            fallos += any(x.startswith("FALLO") for x in lineas)
            print(f"{'FALLO' if any(x.startswith('FALLO') for x in lineas) else 'AVISO'} fidelidad {rel}")
            for x in lineas:
                print(f"   - {x}")
        elif estado == "revisado":
            print(f"OK    fidelidad {rel}")
    for x in planificados_sin_archivo(datos, archivos, asignado):
        print(f"AVISO fidelidad: el plan incluye '{x}' y no existe su .drawio")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
