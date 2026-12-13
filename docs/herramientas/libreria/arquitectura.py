"""Archivo de especificación de la arquitectura (arquitectura.json): carga, valida y dibuja las secuencias.

Es la ÚNICA fuente de contenido del proyecto: qué actores, casos de uso, clases, estados, procesos, componentes, nodos
y escenarios existen. Los diagramas solo deciden cómo se ven. Las secuencias BCE se generan solas desde `escenarios`;
el resto de diagramas se dibujan con generadores que toman los nombres de aquí (A.caso("CU-03")["nombre"]).

Uso:
    python arquitectura.py validar docs/arquitectura.json     # errores, avisos y cobertura
    python arquitectura.py resumen docs/arquitectura.json     # conteo por sección y plan de diagramas
    python arquitectura.py esqueleto docs/arquitectura.json "Nombre del proyecto"

Formato completo y ejemplo: references/especificacion.md de la skill.
"""

import contextlib
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

from drawio import Diagrama, titulo
from idioma import revisar_json
from secuencia import PERMITIDOS, TIPOS, Secuencia

SECCIONES = ("proyecto", "actores", "casos_uso", "clases", "relaciones", "estados", "procesos", "componentes",
             "dependencias", "despliegue", "escenarios", "diagramas")
TIPOS_ACTOR = ("humano", "sistema")
TIPOS_CLASE = ("clase", "abstracta", "enumeracion")
TIPOS_RELACION = ("asociacion", "composicion", "agregacion", "herencia", "dependencia")
# Tipo de relación de la especificación -> tipo de drawio.relacion()
RELACION_DIBUJO = {"asociacion": "asoc", "composicion": "comp", "agregacion": "agreg", "herencia": "gen", "dependencia": "dep"}
TIPOS_NODO = ("inicio", "accion", "decision", "fork", "join", "fin", "fin_flujo")
TIPOS_COMPONENTE = ("componente", "base_datos", "externo")
TIPOS_MARCO = ("alt", "opt", "loop", "par", "break", "critical", "neg")
ESTILOS_MENSAJE = ("sinc", "asinc", "resp")
# Tipo de diagrama del plan -> (sección de la que toma sus elementos, vista 4+1)
PLAN = {
    "casos_uso": ("casos_uso", "05-escenarios"),
    "clases": ("clases", "01-vista-logica"),
    "estados": ("estados", "01-vista-logica"),
    "actividades": ("procesos", "02-vista-procesos"),
    "componentes": ("componentes", "03-vista-desarrollo"),
    "despliegue": ("despliegue", "04-vista-fisica"),
}


def slug(texto: str) -> str:
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plano).strip("-")


# ------------------------------------------------------------------ carga y acceso
class Arquitectura:
    """Acceso por id a los elementos de la especificación (para los generadores)."""

    def __init__(self, datos: dict) -> None:
        self.datos = datos

    def __getitem__(self, seccion):
        return self.datos.get(seccion, [])

    def _buscar(self, seccion, ident):
        elementos = self.datos.get("despliegue", {}).get("nodos", []) if seccion == "nodos" else self.datos.get(seccion, [])
        for e in elementos:
            if e.get("id") == ident:
                return e
        raise KeyError(f"'{ident}' no existe en '{seccion}' de arquitectura.json")

    def actor(self, ident):
        return self._buscar("actores", ident)

    def caso(self, ident):
        return self._buscar("casos_uso", ident)

    def clase(self, ident):
        return self._buscar("clases", ident)

    def estados(self, ident):
        return self._buscar("estados", ident)

    def proceso(self, ident):
        return self._buscar("procesos", ident)

    def componente(self, ident):
        return self._buscar("componentes", ident)

    def nodo(self, ident):
        return self._buscar("nodos", ident)

    def escenario(self, ident):
        return self._buscar("escenarios", ident)


def cargar(ruta) -> Arquitectura:
    ruta = Path(ruta)
    try:
        return Arquitectura(json.loads(ruta.read_text(encoding="utf-8")))
    except FileNotFoundError:
        raise SystemExit(f"No existe {ruta}") from None
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{ruta.name} no es JSON válido (línea {exc.lineno}, columna {exc.colno}): {exc.msg}. "
                         "Revisa comas finales, comillas y llaves.") from None


def esqueleto(nombre: str) -> dict:
    return {"proyecto": {"nombre": nombre, "descripcion": ""}, "actores": [], "casos_uso": [], "clases": [],
            "relaciones": [], "estados": [], "procesos": [], "componentes": [], "dependencias": [],
            "despliegue": {"nodos": [], "enlaces": []}, "escenarios": [], "diagramas": []}


# ------------------------------------------------------------------ validación
def validar(datos: dict) -> tuple[list[str], list[str]]:
    """(errores, avisos). Los errores impiden construir; los avisos señalan huecos o nombres inconsistentes."""
    errores: list[str] = []
    avisos: list[str] = []
    err, aviso = errores.append, avisos.append

    if not isinstance(datos, dict):
        return ["la raíz debe ser un objeto JSON"], []
    for clave in datos:
        if clave not in SECCIONES:
            aviso(f"sección desconocida '{clave}': se ignora")
    if not str((datos.get("proyecto") or {}).get("nombre", "")).strip():
        err("proyecto.nombre es obligatorio")

    def lista(seccion):
        valor = datos.get(seccion, [])
        if not isinstance(valor, list):
            err(f"'{seccion}' debe ser una lista")
            return []
        return [x for x in valor if isinstance(x, dict) or err(f"{seccion}: cada elemento debe ser un objeto")]

    def con_ids(seccion, obligatorios, sub=None, elementos=None):
        """Comprueba campos obligatorios e ids únicos; devuelve el conjunto de ids."""
        vistos: set[str] = set()
        for n, e in enumerate(elementos if elementos is not None else lista(seccion)):
            ident = e.get("id")
            donde = f"{sub or seccion}[{n}]" + (f" ('{ident}')" if ident else "")
            for campo in obligatorios:
                if e.get(campo) in (None, "", []):
                    err(f"{donde}: falta '{campo}'")
            if ident in vistos:
                err(f"{donde}: id repetido")
            if ident:
                vistos.add(ident)
        return vistos

    def comprobar(valor, validos, donde):
        if valor is not None and valor not in validos:
            err(f"{donde}: '{valor}' no existe (válidos: {', '.join(sorted(validos))})")

    # actores y casos de uso
    actores = con_ids("actores", ("id", "nombre", "tipo"))
    for a in lista("actores"):
        if a.get("tipo") and a["tipo"] not in TIPOS_ACTOR:
            err(f"actores '{a.get('id')}': tipo '{a['tipo']}' no válido ({', '.join(TIPOS_ACTOR)})")
    casos = con_ids("casos_uso", ("id", "nombre"))
    referenciados: set[str] = set()
    for c in lista("casos_uso"):
        for a in c.get("actores", []):
            comprobar(a, actores, f"casos_uso '{c.get('id')}'.actores")
        for otro in c.get("incluye", []):
            comprobar(otro, casos, f"casos_uso '{c.get('id')}'.incluye")
            referenciados.add(otro)
        for campo in ("extiende", "especializa"):
            if c.get(campo):
                destino = c[campo].get("caso") if isinstance(c[campo], dict) else c[campo]
                comprobar(destino, casos, f"casos_uso '{c.get('id')}'.{campo}")
                referenciados.add(destino)
    usados = {a for c in lista("casos_uso") for a in c.get("actores", [])}
    for a in sorted(actores - usados):
        aviso(f"el actor '{a}' no participa en ningún caso de uso")
    for c in lista("casos_uso"):
        if not c.get("actores") and c.get("id") not in referenciados and not c.get("incluye") \
                and not c.get("extiende") and not c.get("especializa"):
            aviso(f"el caso de uso '{c.get('id')}' no tiene actor ni se relaciona con otro caso")

    # dominio
    clases = con_ids("clases", ("id", "nombre"))
    for c in lista("clases"):
        if c.get("tipo") and c["tipo"] not in TIPOS_CLASE:
            err(f"clases '{c.get('id')}': tipo '{c['tipo']}' no válido ({', '.join(TIPOS_CLASE)})")
    con_relacion: set[str] = set()
    for n, r in enumerate(lista("relaciones")):
        donde = f"relaciones[{n}]"
        for extremo in ("de", "a"):
            comprobar(r.get(extremo), clases, f"{donde}.{extremo}")
        comprobar(r.get("tipo", "asociacion"), TIPOS_RELACION, f"{donde}.tipo")
        con_relacion |= {r.get("de"), r.get("a")}
    for c in lista("clases"):
        if c.get("tipo") != "enumeracion" and c.get("id") not in con_relacion and len(clases) > 1:
            aviso(f"la clase '{c.get('id')}' no tiene ninguna relación")

    # estados
    maquinas = con_ids("estados", ("id", "nombre", "estados"))
    for m in lista("estados"):
        nombres = set(m.get("estados", []))
        if m.get("entidad"):
            comprobar(m["entidad"], clases, f"estados '{m.get('id')}'.entidad")
        for n, t in enumerate(m.get("transiciones", [])):
            for extremo in ("de", "a"):
                comprobar(t.get(extremo), nombres, f"estados '{m.get('id')}'.transiciones[{n}].{extremo}")
        for campo in ("inicial", "finales"):
            valores = m.get(campo, [])
            for v in ([valores] if isinstance(valores, str) else valores):
                comprobar(v, nombres, f"estados '{m.get('id')}'.{campo}")

    # procesos (diagramas de actividades)
    procesos = con_ids("procesos", ("id", "nombre", "nodos"))
    for p in lista("procesos"):
        carriles = set(p.get("carriles", []))
        nodos = con_ids("procesos", ("id", "tipo"), sub=f"procesos '{p.get('id')}'.nodos", elementos=p.get("nodos", []))
        for n in p.get("nodos", []):
            comprobar(n.get("tipo"), TIPOS_NODO, f"procesos '{p.get('id')}' nodo '{n.get('id')}'.tipo")
            if carriles and n.get("carril"):
                comprobar(n["carril"], carriles, f"procesos '{p.get('id')}' nodo '{n.get('id')}'.carril")
            if n.get("tipo") in ("accion", "decision") and not n.get("nombre"):
                err(f"procesos '{p.get('id')}' nodo '{n.get('id')}': falta 'nombre'")
        for n, f in enumerate(p.get("flujos", [])):
            for extremo in ("de", "a"):
                comprobar(f.get(extremo), nodos, f"procesos '{p.get('id')}'.flujos[{n}].{extremo}")

    # componentes y dependencias
    componentes = con_ids("componentes", ("id", "nombre"))
    for c in lista("componentes"):
        comprobar(c.get("tipo", "componente"), TIPOS_COMPONENTE, f"componentes '{c.get('id')}'.tipo")
    con_dependencia: set[str] = set()
    for n, dep in enumerate(lista("dependencias")):
        for extremo in ("de", "a"):
            comprobar(dep.get(extremo), componentes, f"dependencias[{n}].{extremo}")
        con_dependencia |= {dep.get("de"), dep.get("a")}
    for c in sorted(componentes - con_dependencia):
        if len(componentes) > 1:
            aviso(f"el componente '{c}' no tiene ninguna dependencia")

    # despliegue
    desp = datos.get("despliegue", {})
    nodos_desp: set[str] = set()
    if desp:
        if not isinstance(desp, dict):
            err("'despliegue' debe ser un objeto con 'nodos' y 'enlaces'")
        else:
            nodos_desp = con_ids("despliegue", ("id", "nombre"), sub="despliegue.nodos", elementos=desp.get("nodos", []))
            for n in desp.get("nodos", []):
                if n.get("en"):
                    comprobar(n["en"], nodos_desp, f"despliegue nodo '{n.get('id')}'.en")
                for ref in n.get("componentes", []):
                    comprobar(ref, componentes, f"despliegue nodo '{n.get('id')}'.componentes")
            for n, e in enumerate(desp.get("enlaces", [])):
                for extremo in ("de", "a"):
                    comprobar(e.get(extremo), nodos_desp, f"despliegue.enlaces[{n}].{extremo}")

    # escenarios (secuencias BCE)
    con_ids("escenarios", ("id", "participantes", "pasos"))
    nombres_actor = {a.get("nombre") for a in lista("actores")}
    nombres_clase = {c.get("nombre") for c in lista("clases")}
    con_escenario: set[str] = set()
    for esc in lista("escenarios"):
        donde = f"escenarios '{esc.get('id')}'"
        if esc.get("caso_uso"):
            comprobar(esc["caso_uso"], casos, f"{donde}.caso_uso")
            con_escenario.add(esc["caso_uso"])
        partes: dict[str, dict] = {}
        for p in esc.get("participantes", []):
            if p.get("id") in partes:
                err(f"{donde}: participante '{p.get('id')}' repetido")
            partes[p.get("id")] = p
            if not p.get("id") or not p.get("nombre"):
                err(f"{donde}: cada participante necesita 'id' y 'nombre'")
            tipo = p.get("tipo")
            if tipo not in TIPOS:
                err(f"{donde}: participante '{p.get('id')}' con tipo '{tipo}' (válidos: {', '.join(TIPOS)})")
            elif tipo == "caja" and not p.get("estereotipo"):
                err(f"{donde}: la caja '{p.get('id')}' necesita 'estereotipo' (p. ej. 'base de datos', 'sistema externo')")
            if tipo == "actor" and nombres_actor and p.get("nombre") not in nombres_actor:
                aviso(f"{donde}: el actor '{p.get('nombre')}' no está en la sección 'actores' (usa el mismo nombre)")
            if tipo == "entity" and nombres_clase and p.get("nombre") not in nombres_clase:
                aviso(f"{donde}: la entity '{p.get('nombre')}' no está en 'clases' (usa el mismo nombre que la clase)")
        _revisar_pasos(esc.get("pasos", []), partes, donde, err, aviso)
    if datos.get("escenarios") is not None and casos - con_escenario:
        sin = sorted(casos - con_escenario)
        aviso(f"{len(sin)} casos de uso sin escenario de secuencia: {', '.join(sin)}")

    # plan de diagramas y cobertura
    existentes = {"casos_uso": casos, "clases": clases, "estados": maquinas, "procesos": procesos,
                  "componentes": componentes, "despliegue": nodos_desp}
    cubiertos: dict[str, set[str]] = {k: set() for k in existentes}
    for n, dg in enumerate(lista("diagramas")):
        donde = f"diagramas[{n}]"
        if dg.get("tipo") not in PLAN:
            err(f"{donde}: tipo '{dg.get('tipo')}' no válido (válidos: {', '.join(PLAN)}; las secuencias salen de 'escenarios')")
            continue
        if not dg.get("nombre"):
            err(f"{donde}: falta 'nombre'")
        seccion = PLAN[dg["tipo"]][0]
        incluye = dg.get("incluye")
        for ref in incluye or []:
            comprobar(ref, existentes[seccion], f"{donde}.incluye")
        cubiertos[seccion] |= set(incluye) if incluye is not None else existentes[seccion]
    if datos.get("diagramas"):
        for seccion, ids in existentes.items():
            if ids - cubiertos[seccion]:
                aviso(f"{seccion} sin diagrama en el plan: {', '.join(sorted(ids - cubiertos[seccion]))}")

    # idioma: los nombres se dibujan tal cual, así que el JSON ya debe venir en español
    ingles = revisar_json(datos)
    if ingles:
        muestra = ", ".join(f"'{t}'" for t in ingles[:8]) + (f" y {len(ingles) - 8} más" if len(ingles) > 8 else "")
        aviso(f"{len(ingles)} textos en inglés que saldrían en los diagramas: {muestra}")
    return errores, avisos


def _revisar_pasos(pasos, partes, donde, err, aviso, ruta="pasos"):
    if not isinstance(pasos, list):
        err(f"{donde}: '{ruta}' debe ser una lista")
        return
    for i, p in enumerate(pasos):
        aqui = f"{donde}.{ruta}[{i}]"
        if not isinstance(p, dict):
            err(f"{aqui}: cada paso debe ser un objeto")
        elif "marco" in p:
            if p["marco"] not in TIPOS_MARCO:
                err(f"{aqui}: marco '{p['marco']}' no válido ({', '.join(TIPOS_MARCO)})")
            ramas = p.get("ramas") or [{"guarda": p.get("guarda"), "pasos": p.get("pasos")}]
            if p["marco"] == "alt" and len(ramas) < 2:
                aviso(f"{aqui}: un 'alt' necesita al menos dos ramas (usa 'opt' si solo hay una)")
            for k, r in enumerate(ramas):
                if not r.get("guarda"):
                    err(f"{aqui}: la rama {k + 1} necesita 'guarda', p. ej. \"[pago aprobado]\"")
                _revisar_pasos(r.get("pasos") or [], partes, aqui, err, aviso, f"ramas[{k}].pasos")
        elif "espacio" in p:
            if not isinstance(p["espacio"], (int, float)):
                err(f"{aqui}: 'espacio' debe ser un número")
        elif "de" in p:
            for extremo in ("de", "a"):
                if p.get(extremo) not in partes:
                    err(f"{aqui}: '{extremo}'='{p.get(extremo)}' no es un participante del escenario")
            if not p.get("texto"):
                err(f"{aqui}: falta 'texto'")
            estilo = p.get("estilo", "sinc")
            if estilo not in ESTILOS_MENSAJE:
                err(f"{aqui}: estilo '{estilo}' no válido ({', '.join(ESTILOS_MENSAJE)})")
            origen, destino = partes.get(p.get("de")), partes.get(p.get("a"))
            if origen and destino and estilo != "resp" and p["de"] != p["a"] and origen.get("tipo") in PERMITIDOS \
                    and destino.get("tipo") not in PERMITIDOS[origen["tipo"]]:
                aviso(f"{aqui}: BCE - {origen['tipo']} '{origen['nombre']}' llama a {destino.get('tipo')} "
                      f"'{destino['nombre']}' (un {origen['tipo']} solo llama a: {', '.join(sorted(PERMITIDOS[origen['tipo']]))})")
            if p.get("activa"):
                _revisar_pasos(p["activa"], partes, aqui, err, aviso, "activa")
        else:
            err(f"{aqui}: un paso necesita 'de'/'a'/'texto', o 'marco', o 'espacio'")


# ------------------------------------------------------------------ secuencias BCE desde la especificación
def _emitir(s: Secuencia, pasos) -> None:
    for p in pasos:
        if "marco" in p:
            ramas = p.get("ramas") or [{"guarda": p.get("guarda", ""), "pasos": p.get("pasos", [])}]
            with s.marco(p["marco"], ramas[0]["guarda"]) as m:
                for k, rama in enumerate(ramas):
                    if k:
                        m.sino(rama["guarda"])
                    _emitir(s, rama.get("pasos") or [])
        elif "espacio" in p:
            s.espacio(int(p["espacio"]))
        else:
            s.msg(p["de"], p["a"], p["texto"], p.get("estilo", "sinc"))
            if p.get("activa"):
                with s.activo(p["a"]):
                    _emitir(s, p["activa"])


def construir_secuencia(esc: dict, caso: dict | None) -> tuple[Diagrama, str, list[str]]:
    """Diagrama de secuencia BCE de un escenario. Devuelve (diagrama, título, avisos de la librería)."""
    texto = esc.get("titulo") or (f"{caso['id']} {caso['nombre']}" if caso else esc["id"])
    participantes = [(p["id"], p["nombre"], p["tipo"], p["estereotipo"]) if p["tipo"] == "caja"
                     else (p["id"], p["nombre"], p["tipo"]) for p in esc["participantes"]]
    d = Diagrama(f"seq-{esc['id']}", texto, 1200, 800)
    titulo(d, texto, "Escenarios (+1) - Diagrama de secuencia UML (análisis BCE)")
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        s = Secuencia(d, participantes)
        _emitir(s, esc["pasos"])
        s.terminar()
    return d, texto, [x for x in salida.getvalue().splitlines() if x.startswith("AVISO")]


def escribir_secuencias(arq: Arquitectura, carpeta: Path) -> list[tuple[Path, list[str]]]:
    """Escribe un .drawio por escenario en `carpeta`. Devuelve [(ruta, avisos)]."""
    resultado = []
    for esc in arq["escenarios"]:
        caso = next((c for c in arq["casos_uso"] if c.get("id") == esc.get("caso_uso")), None)
        d, texto, avisos = construir_secuencia(esc, caso)
        ruta = carpeta / f"secuencia-{slug(texto)}.drawio"
        d.guardar(ruta)
        resultado.append((ruta, avisos))
    return resultado


# ------------------------------------------------------------------ línea de comandos
def resumen(datos: dict) -> str:
    n = lambda s: len(datos.get(s, [])) if isinstance(datos.get(s, []), list) else 0  # noqa: E731
    nodos = len((datos.get("despliegue") or {}).get("nodos", []))
    lineas = [f"Proyecto: {(datos.get('proyecto') or {}).get('nombre', '?')}",
              f"  {n('actores')} actores, {n('casos_uso')} casos de uso, {n('clases')} clases, {n('relaciones')} relaciones",
              f"  {n('estados')} máquinas de estados, {n('procesos')} procesos, {n('componentes')} componentes, "
              f"{n('dependencias')} dependencias, {nodos} nodos de despliegue, {n('escenarios')} escenarios"]
    plan = datos.get("diagramas", [])
    lineas.append(f"Plan: {len(plan)} diagramas + {n('escenarios')} secuencias automáticas")
    for dg in plan:
        lineas.append(f"  - {dg.get('tipo')}: {dg.get('nombre')} ({PLAN.get(dg.get('tipo'), ('', '?'))[1]})")
    return "\n".join(lineas)


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):  # tildes bien aunque la salida vaya por tubería (Windows usa cp1252)
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) < 2 or argv[0] not in ("validar", "resumen", "esqueleto"):
        print(__doc__)
        return 2
    orden, ruta = argv[0], Path(argv[1])
    if orden == "esqueleto":
        if ruta.exists():
            raise SystemExit(f"Ya existe {ruta}")
        ruta.write_text(json.dumps(esqueleto(argv[2] if len(argv) > 2 else "Proyecto"), indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(f"Creado {ruta}")
        return 0
    arq = cargar(ruta)
    if orden == "resumen":
        print(resumen(arq.datos))
        return 0
    errores, avisos = validar(arq.datos)
    for e in errores:
        print(f"ERROR {e}")
    for a in avisos:
        print(f"AVISO {a}")
    print(f"\n{len(errores)} errores, {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
