"""Clases del módulo Casilleros, agrupadas por la carpeta del repositorio donde viven."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libreria"))

from arquitectura import RELACION_DIBUJO, cargar
from drawio import Diagrama, clase, paquete, relacion, titulo
from paleta import AMARILLO, AMARILLO_B, AZUL, AZUL_B, VERDE, VERDE_B

DOCS = Path(__file__).resolve().parents[2]
A = cargar(DOCS / "arquitectura.json")
SALIDA = DOCS / "01-vista-logica" / "clases-modulo-casilleros.drawio"
PLAN = A["diagramas"][2]

d = Diagrama("cls", PLAN["nombre"], 1230, 1050)
titulo(d, PLAN["nombre"], "Diagrama de clases UML · Vista lógica")
paquete(d, "p-c", A.clase("controlador")["paquete"], 30, 120, 320, 910, AZUL, AZUL_B)
paquete(d, "p-m", A.clase("casillero")["paquete"], 450, 120, 350, 910, VERDE, VERDE_B)
paquete(d, "p-g", A.clase("token")["paquete"], 910, 120, 290, 910, AMARILLO, AMARILLO_B)


def dibujar(ident, x, y, w):
    c = A.clase(ident)
    return clase(d, ident, c["nombre"], c["atributos"], c["operaciones"], x, y, w)


dibujar("controlador", 50, 290, 280)
y = 165
for ident in ("casillero", "asignacion", "miembro"):
    y += dibujar(ident, 490, y, 270)[3] + 110
dibujar("token", 940, 175, 230)
dibujar("base-datos", 940, 450, 230)

ARRIBA = 100  # banda libre sobre los paquetes
ctl, token = d.geo["controlador"], d.geo["token"]
for i, r in enumerate(A["relaciones"]):
    extra = {}
    if (r["de"], r["a"]) == ("controlador", "token"):
        extra = {"salida": (0.5, 0), "entrada": (0.5, 0),
                 "puntos": [(ctl[0] + ctl[2] / 2, ARRIBA), (token[0] + token[2] / 2, ARRIBA)]}
    elif r["a"] in ("casillero", "miembro") and r["de"] == "asignacion":
        s, e = d.enlace_v(r["de"], r["a"])
        extra = {"salida": s, "entrada": e, "recta": True}
    relacion(d, f"r{i}", r["de"], r["a"], RELACION_DIBUJO[r["tipo"]], r["nombre"], r.get("mult_de"), r.get("mult_a"), **extra)
d.guardar(SALIDA)
print("Generado", SALIDA)
