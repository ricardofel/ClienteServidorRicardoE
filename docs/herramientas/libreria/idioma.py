"""Idioma de los diagramas: en un proyecto en español, todo lo que se lee en un diagrama va en español.

Incluye lo que más se escapa: nombres de clase, atributos, operaciones, tipos de dato, paquetes y estereotipos. Que el
código esté en inglés no cambia la regla: el diagrama va en español y la equivalencia con el código se documenta aparte.

Se permite en inglés: nombres propios de tecnologías (TECNOLOGIAS), verbos HTTP en mayúsculas, las palabras clave UML
«include» y «extend», y lo que liste `proyecto.terminos_permitidos` en arquitectura.json. Con `proyecto.idioma`
distinto de "es" no se revisa nada.

Uso:
    python idioma.py <carpeta docs>        # revisa arquitectura.json y todos los .drawio
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Solo palabras que no existen en español: nada de "actor", "control", "once", "red", "has", "plan" o "final".
# Tampoco los préstamos de uso corriente: login, stock, app, email, host, token, web.
INGLES = set("""
 abstract account accounts add address all amount and any appointment array artifact assign assigned assignment
 assignments authenticate authentication authorization available bill body booking bool boolean browser build button
 buyer by cancel cart category char check child class classes click client clients close collection component
 components config connection container containers controller controllers count course create created current customer
 customers data database databases date datetime delete deleted deploy description device devices disable
 double draw edit eligible employee enable engine entities entity entry enum enumeration environment event events
 exclude execution exists external false fetch field fields file files filter find first flight float folder for form
 from gateway get getter handle handler have helper history home index input insert instance int integer interface
 internal inventory invoice is item items job key last layout list listener load location locker lockers log logout
 long main maintenance make manage manager map member members message messages method model models my name network new
 next node nodes not notification notifications notify number numbers object of open order orders other output owner
 page parent passenger password path patient payment payments phone price print private process product products
 profile protected provider public push query queue read record register registration release released remove rent
 report reports repository request requests reset response return returns role roles room row rows run save schedule
 schema school screen search select seller send server servers service services session set setter setting settings
 setup shipment shipping show sign since size sort source start state status step stop storage store string student
 students submit supplier support system table task tasks teacher text the their this time timestamp title to toggle
 tool track transaction true type types unique unknown until update updated upload use user username users validate
 value values vendor verify view views void warehouse website when where with worker write year your
""".split())

TECNOLOGIAS = ("Node.js", "Express.js", "Next.js", "Nest.js", "Vue.js", "JavaScript", "TypeScript", "Spring Boot",
               "SQL Server", "MySQL Workbench", "GitHub Actions", "GitHub", "GitLab", "Google Cloud", "Google Maps",
               "Google Sheets", "App Store", "Play Store", "Google Play", "React Native", "Visual Studio Code",
               "Windows Server", "Elastic Search", "Message Queue Telemetry Transport", "Docker Compose", "Docker Engine", "Pull Request", "App Engine",
               "Amazon Web Services", "Firebase Cloud Messaging", "Active Directory", "Power BI", "PayPal", "OpenAPI",
               "WebSocket", "OAuth", "OpenID Connect", "JSON Web Token")
VERBOS_HTTP = re.compile(r"\b(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b")
CLAVES_UML = re.compile(r"«\s*(?:include|extend)\s*»", re.I)
# URL, rutas y archivos (app.apk, /api/orders, gimnasio_db.sql): son nombres reales, no rótulos traducibles
LITERALES = re.compile(r"https?://\S+|(?<!\w)/[\w/{}.:-]+|\b[\w-]+\.(?:php|js|ts|py|java|jar|war|apk|ipa|exe|sql|json|xml|"
                       r"ya?ml|html|css|env|conf|dll|so|sh|csv|pdf)\b", re.I)
PALABRA = re.compile(r"[A-Z]{2,}s(?![a-z])|[A-ZÁÉÍÓÚÑÜ]?[a-záéíóúñü]+|[A-ZÁÉÍÓÚÑÜ]+(?![a-záéíóúñü])")
# Claves de arquitectura.json cuyo valor no se dibuja (referencias internas y vocabulario cerrado de la especificación)
NO_VISIBLES = {"id", "tipo", "estilo", "de", "a", "en", "actores", "incluye", "caso", "especializa", "marco", "caso_uso",
               "entidad", "inicial", "finales", "idioma", "terminos_permitidos", "mult_de", "mult_a", "descripcion"}


def permitidos(datos: dict) -> tuple[str, ...]:
    return tuple((datos.get("proyecto") or {}).get("terminos_permitidos") or ())


def en_espanol(datos: dict) -> bool:
    return str((datos.get("proyecto") or {}).get("idioma") or "es").lower().startswith("es")


def en_ingles(texto: str, extra=()) -> list[str]:
    """Palabras en inglés de un texto visible. Separa camelCase y guiones bajos: getAll -> get, All."""
    for termino in sorted((*TECNOLOGIAS, *extra), key=len, reverse=True):
        texto = re.sub(rf"(?<!\w){re.escape(termino)}(?!\w)", " ", texto, flags=re.I)
    for patron in (CLAVES_UML, VERBOS_HTTP, LITERALES):
        texto = patron.sub(" ", texto)
    return [p for p in PALABRA.findall(texto) if p.lower() in INGLES]


def _visibles(valor, clave=""):
    """Recorre arquitectura.json y entrega los textos que acaban dibujados."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            if k not in NO_VISIBLES and not (k in ("extiende",) and isinstance(v, str)):
                yield from _visibles(v, k)
    elif isinstance(valor, list):
        if clave != "componentes" or not all(isinstance(x, str) for x in valor):  # en un nodo son ids
            for v in valor:
                yield from _visibles(v, clave)
    elif isinstance(valor, str):
        yield valor


def revisar_json(datos: dict) -> list[str]:
    """Textos visibles de arquitectura.json con palabras en inglés, sin repetir y en orden."""
    if not en_espanol(datos):
        return []
    extra = permitidos(datos)
    return list(dict.fromkeys(t for t in _visibles(datos) if en_ingles(t, extra)))


def revisar_drawio(ruta: Path, datos: dict) -> list[str]:
    """Una línea por texto en inglés dibujado. Cubre también lo que no sale del JSON: títulos, subtítulos, rótulos
    escritos en el generador y textos por defecto de la librería."""
    from fidelidad import leer  # aquí dentro: fidelidad no hace falta para revisar solo el JSON

    if not en_espanol(datos):
        return []
    extra, vistos = permitidos(datos), {}
    for celda in leer(Path(ruta)).values():
        for linea in celda.lineas:
            palabras = en_ingles(linea, extra)
            if palabras:
                vistos.setdefault(linea, palabras)
    return [f"texto en inglés: '{t}' ({', '.join(dict.fromkeys(p))})" for t, p in vistos.items()]


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) != 1:
        print(__doc__)
        return 2
    docs = Path(argv[0])
    datos = json.loads((docs / "arquitectura.json").read_text(encoding="utf-8"))
    total = 0
    for t in revisar_json(datos):
        total += 1
        print(f"AVISO arquitectura.json: texto en inglés: '{t}'")
    for f in sorted(docs.glob("[0-9][0-9]-*/*.drawio")):
        for linea in revisar_drawio(f, datos):
            total += 1
            print(f"FALLO {f.name}: {linea}")
    print(f"\n{total} textos en inglés")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
