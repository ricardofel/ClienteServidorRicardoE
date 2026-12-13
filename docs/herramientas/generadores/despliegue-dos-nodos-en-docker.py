"""Despliegue: nodo cliente y nodo servidor simulados con Docker en un solo PC."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libreria"))

from arquitectura import cargar
from componentes import camino, nodo
from drawio import Diagrama, titulo
from paleta import AMARILLO, AMARILLO_B, AZUL, AZUL_B, BLANCO, GRIS, GRIS_B, NEGRO, VERDE, VERDE_B

DOCS = Path(__file__).resolve().parents[2]
A = cargar(DOCS / "arquitectura.json")
SALIDA = DOCS / "04-vista-fisica" / "despliegue-dos-nodos-en-docker.drawio"
PLAN = A["diagramas"][4]
D = A["despliegue"]

d = Diagrama("dep", PLAN["nombre"], 1320, 600)
titulo(d, PLAN["nombre"], "Diagrama de despliegue UML · Vista física")

CAJA = {"pc": (30, 80, 1260, 500, GRIS, GRIS_B), "nav": (60, 275, 170, 70, BLANCO, NEGRO),
        "docker": (390, 130, 870, 420, BLANCO, GRIS_B), "n1": (420, 190, 290, 180, AZUL, AZUL_B),
        "c-cli": (460, 260, 210, 90, BLANCO, NEGRO), "n2": (920, 190, 310, 330, VERDE, VERDE_B),
        "c-app": (960, 260, 230, 90, BLANCO, NEGRO), "c-db": (960, 410, 230, 90, AMARILLO, AMARILLO_B)}
for n in D["nodos"]:
    x, y, w, h, relleno, borde = CAJA[n["id"]]
    texto = "<br>".join([f"«{n['estereotipo']}»", f"<b>{n['nombre']}</b>", *n.get("artefactos", [])])
    nodo(d, n["id"], texto, x, y, w, h, relleno, borde, tam=8 if n["id"].startswith("c-") else 12)
for i, e in enumerate(D["enlaces"]):
    vertical = e["de"] == "c-app"
    s, t = (d.enlace_v if vertical else d.enlace_h)(e["de"], e["a"])
    camino(d, f"k{i}", e["de"], e["a"], e["protocolo"], salida=s, entrada=t)
d.guardar(SALIDA)
print("Generado", SALIDA)
