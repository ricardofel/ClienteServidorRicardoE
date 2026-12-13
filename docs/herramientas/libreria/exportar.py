"""Exporta .drawio a PNG, SVG o PDF con la línea de comandos de draw.io Desktop (gratis, sin APIs).

Uso:
    python exportar.py diagrama.drawio                 # PNG junto al archivo
    python exportar.py diagrama.drawio --formato svg   # SVG
    python exportar.py carpeta/ --formato png          # todos los .drawio de la carpeta
Opciones: --escala 2 (nitidez del PNG), --sin-xml (PNG sin el XML incrustado).

Por defecto el PNG lleva el XML incrustado (.drawio.png): se puede volver a abrir y editar en draw.io.
Busca draw.io en la variable DRAWIO_CLI, en el PATH y en las rutas habituales de Windows, macOS y Linux.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def buscar_drawio() -> str | None:
    if os.environ.get("DRAWIO_CLI") and Path(os.environ["DRAWIO_CLI"]).exists():
        return os.environ["DRAWIO_CLI"]
    for nombre in ("drawio", "draw.io", "drawio.exe"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    candidatos = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "draw.io" / "draw.io.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "draw.io" / "draw.io.exe",
        Path("/Applications/draw.io.app/Contents/MacOS/draw.io"),
        Path("/opt/drawio/drawio"),
        Path("/usr/bin/drawio"),
    ]
    for c in candidatos:
        if c.exists():
            return str(c)
    return None


def exportar(cli: str, origen: Path, formato: str, escala: float, con_xml: bool, destino: Path | None = None) -> Path:
    if destino is not None:
        destino.parent.mkdir(parents=True, exist_ok=True)
        salida = destino
    elif formato == "png" and con_xml:
        salida = origen.with_name(origen.stem + ".drawio.png") if origen.suffix == ".drawio" else origen.with_suffix(".png")
    else:
        salida = origen.with_suffix("." + formato)
    orden = [cli, "-x", "-f", formato, "-b", "10", "-o", str(salida)]
    if formato == "png":
        orden += ["-s", str(escala)]
        if con_xml:
            orden += ["-e"]
    orden.append(str(origen))
    resultado = subprocess.run(orden, capture_output=True, text=True, timeout=120)
    if resultado.returncode != 0 or not salida.exists():
        raise RuntimeError((resultado.stderr or resultado.stdout or "sin salida").strip())
    return salida


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):  # tildes bien aunque la salida vaya por tubería (Windows usa cp1252)
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("destinos", nargs="+")
    ap.add_argument("--formato", choices=["png", "svg", "pdf"], default="png")
    ap.add_argument("--escala", type=float, default=2.0)
    ap.add_argument("--sin-xml", action="store_true")
    args = ap.parse_args()

    cli = buscar_drawio()
    if not cli:
        print("No encuentro draw.io Desktop. Instálalo (winget install JGraph.Draw) o define DRAWIO_CLI con la ruta del .exe.")
        return 1

    archivos: list[Path] = []
    for d in map(Path, args.destinos):
        archivos += sorted(d.rglob("*.drawio")) if d.is_dir() else [d]
    fallos = 0
    for f in archivos:
        try:
            print("OK ", exportar(cli, f, args.formato, args.escala, not args.sin_xml))
        except Exception as exc:  # noqa: BLE001
            fallos += 1
            print(f"FALLO {f}: {exc}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
