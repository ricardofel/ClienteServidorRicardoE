"""Actividades: asignar y liberar un casillero, con un carril por responsable."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libreria"))

from actividades import carril, flujo
from arquitectura import cargar
from drawio import ACCION, DECISION, FINAL, INICIAL, Diagrama, titulo
from paleta import AMARILLO, AMARILLO_B, AZUL, AZUL_B, VERDE, VERDE_B

DOCS = Path(__file__).resolve().parents[2]
A = cargar(DOCS / "arquitectura.json")
SALIDA = DOCS / "02-vista-procesos" / "actividades-asignar-y-liberar-un-casillero.drawio"
P = A.proceso("uso-casillero")

d = Diagrama("act", P["nombre"], 1360, 1080)
titulo(d, P["nombre"], "Diagrama de actividades UML · Vista de procesos")
for (nombre, x, w, r, b) in zip(P["carriles"], (20, 480, 1050), (460, 570, 290),
                                (AZUL, VERDE, AMARILLO), (AZUL_B, VERDE_B, AMARILLO_B)):
    carril(d, "c-" + nombre[:3].lower(), nombre, x, 70, w, 980, r, b)

# centro (x, y) de cada nodo: filas cada 95 px; el contenido sale de arquitectura.json
CENTRO = {"ini": (270, 130), "a1": (270, 190), "s1": (610, 190), "a2": (270, 290), "d1": (270, 390), "fin-m": (440, 390),
          "a3": (270, 500), "s2": (610, 500), "d2": (610, 600), "b1": (1195, 600), "e1": (610, 710),
          "d3": (1195, 700), "s3": (910, 700), "e2": (910, 790), "fin-a": (760, 860),
          "a4": (110, 950), "s4": (610, 950), "b2": (1195, 950), "s5": (910, 1010), "fin-l": (760, 1010)}
MEDIDA = {"accion": (160, 50, ACCION), "decision": (40, 40, DECISION), "inicio": (20, 20, INICIAL), "fin": (24, 24, FINAL)}
for n in P["nodos"]:
    w, h, estilo = MEDIDA[n["tipo"]]
    cx, cy = CENTRO[n["id"]]
    d.v(n["id"], n.get("nombre", ""), estilo, cx - w / 2, cy - h / 2, w, h)

RUTA = {("d1", "a4"): {"salida": (0, 0.5), "entrada": (0.5, 0), "puntos": [(110, 390)]},
        ("s1", "a2"): {"salida": (0.5, 1), "entrada": (1, 0.5), "puntos": [(610, 290)]},
        ("e1", "fin-a"): {"salida": (0.5, 1), "entrada": (0, 0.5), "puntos": [(610, 860)]},
        ("s3", "fin-a"): {"salida": (0, 0.5), "entrada": (0.5, 0), "puntos": [(760, 700)]},
        ("e2", "fin-a"): {"salida": (0.5, 1), "entrada": (1, 0.5), "puntos": [(910, 860)]},
        ("d3", "e2"): {"salida": (0.5, 1), "entrada": (1, 0.5), "puntos": [(1195, 790)]},
        ("b2", "s5"): {"salida": (0.5, 1), "entrada": (1, 0.5), "puntos": [(1195, 1010)]}}
for i, f in enumerate(P["flujos"]):
    flujo(d, f"f{i}", f["de"], f["a"], f.get("guarda", ""), **RUTA.get((f["de"], f["a"]), {}))
d.guardar(SALIDA)
print("Generado", SALIDA)
