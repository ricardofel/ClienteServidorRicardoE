"""Casos de uso: vista general del sistema."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libreria"))

from arquitectura import cargar
from casos_uso import LIMITE, PERSONA, asociacion, caso, contenido
from drawio import Diagrama, titulo
from paleta import GRIS, VERDE

DOCS = Path(__file__).resolve().parents[2]
A = cargar(DOCS / "arquitectura.json")
SALIDA = DOCS / "05-escenarios" / "casos-uso-sistema-de-gestion-de-gimnasio.drawio"
PLAN = A["diagramas"][0]

d = Diagrama("ucg", PLAN["nombre"], 920, 560)
titulo(d, PLAN["nombre"], "Diagrama de casos de uso UML · Vista general · En verde, el módulo nuevo; en gris, lo que ya existía")
d.v("admin", A.actor("admin")["nombre"], PERSONA, 110, 265, 40, 70)
contenido(d, "sis", "Sistema de Gestión de Gimnasio", LIMITE, 360, 80, 500, 440)
for i, ident in enumerate(PLAN["incluye"]):
    caso(d, ident, ident, A.caso(ident)["nombre"], 495, 140 + i * 94, "sis", w=230)
    d.celdas[-1] = d.celdas[-1].replace("fillColor=#ffffff", f"fillColor={VERDE if ident == 'CU-04' else GRIS}")
for ident in PLAN["incluye"]:
    asociacion(d, "admin", ident, entrada=(0, 0.5))
d.guardar(SALIDA)
print("Generado", SALIDA)
