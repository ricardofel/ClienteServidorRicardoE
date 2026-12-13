"""Casos de uso: detalle de CU-04 Gestionar casilleros."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libreria"))

from arquitectura import cargar
from casos_uso import ANCLA, LIMITE, PERSONA, asociacion, caso, contenido, extend, include
from drawio import NOTA, Diagrama, titulo

DOCS = Path(__file__).resolve().parents[2]
A = cargar(DOCS / "arquitectura.json")
SALIDA = DOCS / "05-escenarios" / "casos-uso-gestionar-casilleros.drawio"
PLAN = A["diagramas"][1]

d = Diagrama("uce", PLAN["nombre"], 1060, 720)
titulo(d, PLAN["nombre"], "Diagrama de casos de uso UML · detalle de CU-04 · +1 Escenarios")
d.v("admin", A.actor("admin")["nombre"], PERSONA, 60, 340, 40, 70)
contenido(d, "sis", "Módulo Casilleros", LIMITE, 230, 80, 790, 610)

IZQ = [c for c in PLAN["incluye"] if A.caso(c).get("actores")]
for i, ident in enumerate(IZQ):
    caso(d, ident, ident, A.caso(ident)["nombre"], 290, 135 + i * 90, "sis", w=220)
    asociacion(d, "admin", ident, entrada=(0, 0.5))
caso(d, "CU-11", "CU-11", A.caso("CU-11")["nombre"], 750, 135, "sis", w=220)
caso(d, "CU-12", "CU-12", A.caso("CU-12")["nombre"], 750, 440, "sis", w=230)

ext = A.caso("CU-11")["extiende"]
extend(d, "CU-11", ext["caso"], (0, 0.5), (1, 0.5))
contenido(d, "nota", "Condición: " + ext["condicion"], NOTA, 750, 235, 220, 56, "sis")
d.e("ancla", ANCLA + "exitX=0.5;exitY=0;entryX=0.5;entryY=1;", "nota", "CU-11")
for ident, y in zip([c for c in IZQ if A.caso(c).get("incluye")], (0.2, 0.4, 0.6, 0.8)):
    x = 0.5 - (0.25 - (y - 0.5) ** 2) ** 0.5  # punto del contorno del óvalo a esa altura
    include(d, ident, "CU-12", (1, 0.5), (round(x, 4), y))
d.guardar(SALIDA)
print("Generado", SALIDA)
