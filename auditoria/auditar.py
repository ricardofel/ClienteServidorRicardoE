#!/usr/bin/env python3
"""
Auditoría de los ADR del estilo Cliente-Servidor (CS-001 a CS-006).

Revisa los dos nodos encendidos y escribe un informe con fecha y hora en docs/auditoria/.
Cada comprobación sigue la sección "Confirmación" de su ADR. Termina con error si algo no cumple.

Uso, con los nodos arriba:  python auditoria/auditar.py --integrante "Nombre completo"
"""
import argparse, base64, copy, gzip, hashlib, hmac, html, http.client, json, os, re, shutil, subprocess, sys
import tempfile, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.chdir(RAIZ)
ECUADOR = timezone(timedelta(hours=-5))
API = "/api/v1"
CLIENTE, SERVIDOR = "172.28.0.10", "172.28.0.20"
CUMPLE, FALLA, NO_APLICA, NO_VERIFICABLE = "CUMPLE", "NO CUMPLE", "NO APLICA", "NO VERIFICABLE"
ENV = dict(l.strip().split("=", 1) for l in Path(".env").read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#"))
PUERTO = int(ENV.get("PUERTO", 8080))
CONTRATO = json.loads(Path("config/openapi.json").read_text(encoding="utf-8"))
ESQUEMAS = CONTRATO["components"]["schemas"]
resultados = []


# ---------- Ayudas ----------

def correr(*orden, entrada=None, limite=240):
    orden = [shutil.which(orden[0]) or orden[0], *orden[1:]]
    r = subprocess.run(orden, input=None if entrada is None else entrada.encode(), capture_output=True, timeout=limite)
    return r.returncode, r.stdout.decode("utf-8", "replace").strip(), r.stderr.decode("utf-8", "replace").strip()


def en_nodo(servicio, guion, entrada=None):
    return correr("docker", "compose", "exec", "-T", servicio, "sh", "-c", guion, entrada=entrada)


def sql(consulta):
    codigo, salida, error = en_nodo("base-datos", 'psql -h localhost -U "$POSTGRES_USER" -d "$POSTGRES_DB" -qtA -v ON_ERROR_STOP=1', consulta)
    if codigo:
        raise RuntimeError(error)
    return salida


class Navegador:
    """Cliente HTTP mínimo con sus propias cookies. Siempre entra por el nodo cliente"""

    def __init__(self):
        self.cookies, self.ultimas = {}, []

    def pedir(self, metodo, ruta, json_=None, form=None, crudo=None, cabeceras=None):
        c = http.client.HTTPConnection("127.0.0.1", PUERTO, timeout=40)
        h, cuerpo = dict(cabeceras or {}), crudo
        if self.cookies:
            h["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if json_ is not None:
            cuerpo = json.dumps(json_).encode()
            h.setdefault("Content-Type", "application/json")
        if form is not None:
            cuerpo = urllib.parse.urlencode(form).encode()
            h["Content-Type"] = "application/x-www-form-urlencoded"
        c.request(metodo, ruta, cuerpo, h)
        r = c.getresponse()
        texto = r.read()
        self.ultimas = [v for k, v in r.getheaders() if k.lower() == "set-cookie"]
        for linea in self.ultimas:
            nombre, valor = linea.split(";")[0].split("=", 1)
            if valor in ("", "deleted"):
                self.cookies.pop(nombre, None)
            else:
                self.cookies[nombre] = valor
        c.close()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, texto.decode("utf-8", "replace")

    def api(self, metodo, ruta, json_=None, **mas):
        estado, cab, texto = self.pedir(metodo, API + ruta, json_, **mas)
        return estado, (json.loads(texto) if "json" in cab.get("content-type", "") and texto else None), cab

    def entrar(self):
        return self.api("POST", "/auth/token", {"username": ENV.get("ADMIN_USER", "admin"), "password": ENV["ADMIN_PASS"]})


def b64(dato):
    return base64.urlsafe_b64encode(dato).rstrip(b"=").decode()


def firmar_token(datos, alg="HS256"):
    ahora = int(time.time())
    datos = {"iss": "gimnasio-servidor", "aud": "gimnasio-cliente", "sub": "1", "name": "admin", "fam": "0" * 32, "iat": ahora, "exp": ahora + 60, **datos}
    texto = b64(json.dumps({"alg": alg, "typ": "JWT"}).encode()) + "." + b64(json.dumps(datos).encode())
    firma = b64(hmac.new(ENV["JWT_KEY"].encode(), texto.encode(), hashlib.sha256).digest())
    return texto + "." + ("" if alg == "none" else firma)


def codigo_fuente():
    """Código PHP propio sin comentarios"""
    for carpeta in ("config", "models", "controllers", "views", "public"):
        for p in Path(carpeta).rglob("*.php"):
            t = re.sub(r"/\*.*?\*/", "", p.read_text(encoding="utf-8"), flags=re.S)
            yield p, re.sub(r"(^|\s)(//|#).*", "", t)


def tipo_valido(valor, tipos):
    tipos = tipos if isinstance(tipos, list) else [tipos]
    clases = {"string": str, "integer": int, "number": (int, float), "object": dict, "array": list, "null": type(None)}
    return any(isinstance(valor, clases[t]) and not isinstance(valor, bool) for t in tipos)


def contra_esquema(valor, esquema, donde=""):
    """Compara una respuesta con el esquema del contrato. Devuelve la lista de diferencias"""
    if "$ref" in esquema:
        esquema = ESQUEMAS[esquema["$ref"].rsplit("/", 1)[1]]
    if "type" in esquema and not tipo_valido(valor, esquema["type"]):
        return [f"{donde}: tipo distinto"]
    if isinstance(valor, list):
        return [e for i, v in enumerate(valor) for e in contra_esquema(v, esquema.get("items", {}), f"{donde}[{i}]")]
    if isinstance(valor, dict) and "properties" in esquema:
        mal = [f"{donde}.{c}: falta" for c in esquema.get("required", []) if c not in valor]
        mal += [f"{donde}.{c}: no está en el contrato" for c in valor if c not in esquema["properties"]]
        return mal + [e for c, v in valor.items() if c in esquema["properties"] for e in contra_esquema(v, esquema["properties"][c], f"{donde}.{c}")]
    return []


def prueba(adr, titulo):
    def registrar(funcion):
        def ejecutar(ctx):
            try:
                estado, evidencia = funcion(ctx)
            except Exception as e:
                estado, evidencia = FALLA, f"La comprobación no pudo terminar: {type(e).__name__}: {e}"
            if estado is True or estado is False:
                estado = CUMPLE if estado else FALLA
            hora = datetime.now(ECUADOR).strftime("%H:%M:%S")
            resultados.append((adr, titulo, estado, evidencia, hora))
            print(f"[{hora}] {adr:8} {estado:15} {titulo}\n{'':20}{evidencia}", flush=True)
        PRUEBAS.append(ejecutar)
        return ejecutar
    return registrar


PRUEBAS = []


# ---------- Dos nodos ----------

@prueba("NODOS", "Cliente y servidor corren en dos nodos con IP propia")
def _(ctx):
    ips = {}
    for s in ("cliente", "servidor"):
        _, i, _ = correr("docker", "compose", "ps", "-q", s)
        _, t, _ = correr("docker", "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", i)
        ips[s] = t
    return ips == {"cliente": CLIENTE, "servidor": SERVIDOR}, f"cliente {ips['cliente']}, servidor {ips['servidor']}"


@prueba("NODOS", "El nodo cliente no procesa: no tiene PHP ni acceso a la base")
def _(ctx):
    php = en_nodo("cliente", "command -v php || ls /usr/share/nginx/html | grep -v -e assets -e html")[1]
    puerto = en_nodo("cliente", f"nc -z -w 2 {SERVIDOR} 5432")[0]
    web = en_nodo("cliente", f"nc -z -w 2 {SERVIDOR} 80")[0]
    return not php and puerto != 0 and web == 0, f"PHP en el nodo cliente: {'sí' if php else 'no'}; puerto 80 del servidor: {'abierto' if web == 0 else 'cerrado'}; puerto 5432: {'abierto' if puerto == 0 else 'cerrado'}"


# ---------- CS-001 ----------

@prueba("CS-001", "Un rastreador sin JavaScript lee título, precio y datos estructurados de un producto")
def _(ctx):
    p = ctx["producto"]
    estado, _, t = Navegador().pedir("GET", f"/tienda/{p['id']}")
    titulo = re.search(r"<title>(.*?)</title>", t)
    datos = json.loads(re.search(r'ld\+json">(.*?)</script>', t, re.S).group(1))
    visible = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    bien = estado == 200 and p["name"] in titulo.group(1) and f"${p['price']:,.2f}" in visible and float(datos["offers"]["price"]) == p["price"]
    return bien, f"Título «{titulo.group(1)}», precio ${p['price']:.2f} en el HTML y JSON-LD de tipo {datos['@type']}"


@prueba("CS-001", "Las listas de los nueve módulos llegan armadas desde el servidor")
def _(ctx):
    mal = []
    for c in ("member", "class", "payment", "locker", "service", "routine", "mealplan", "access", "product"):
        estado, _, t = ctx["nav"].pedir("GET", f"/index.php?controller={c}&action=index")
        if estado != 200 or ("<table" not in t and "empty" not in t and "Todavía" not in t):
            mal.append(c)
    return not mal, "Nueve páginas con su contenido en el HTML, sin ejecutar JavaScript" if not mal else f"Sin contenido: {mal}"


@prueba("CS-001", "JavaScript inicial de 170 KB o menos, comprimido")
def _(ctx):
    partes = []
    for ruta, nav in (("/tienda", Navegador()), (f"/tienda/{ctx['producto']['id']}", Navegador()), ("/index.php?controller=payment&action=create", ctx["nav"])):
        _, _, t = nav.pedir("GET", ruta)
        total = 0
        for s in re.findall(r'<script[^>]*src="([^"]+)"', t):
            total += len(gzip.compress(nav.pedir("GET", s)[2].encode()))
        partes.append((ruta, total / 1024))
    return max(k for _, k in partes) <= 170, "; ".join(f"{r}: {k:.1f} KB" for r, k in partes)


@prueba("CS-001", "El catálogo se guarda en el nodo cliente y se revalida")
def _(ctx):
    n, p = Navegador(), ctx["producto"]
    n.pedir("GET", "/tienda")
    segunda = n.pedir("GET", "/tienda")[1].get("x-cache")
    nuevo = {k: p[k] for k in ("code", "category", "price")} | {"name": "Producto revalidado"}
    ctx["nav"].api("PUT", f"/products/{p['id']}", nuevo)
    inicio = time.time()
    while time.time() - inicio < 25 and "Producto revalidado" not in n.pedir("GET", "/tienda")[2]:
        time.sleep(0.5)
    tardo = time.time() - inicio
    ctx["nav"].api("PUT", f"/products/{p['id']}", {k: p[k] for k in ("code", "category", "price", "name")})
    return segunda == "HIT" and tardo < 25, f"Segunda visita: {segunda}; un cambio de nombre se vio en la tienda a los {tardo:.1f} s"


@prueba("CS-001", "Lighthouse: LCP de 2,5 s o menos y CLS de 0,1 o menos")
def _(ctx):
    if ctx["rapido"]:
        return NO_VERIFICABLE, "Se omitió con --rapido"
    partes, bien = [], True
    for nombre, ruta in (("catálogo", "/tienda"), ("producto", f"/tienda/{ctx['producto']['id']}")):
        salida = Path(tempfile.gettempdir()) / f"lighthouse-{os.getpid()}.json"
        salida.unlink(missing_ok=True)
        _, _, error = correr("npx", "-y", "lighthouse@12", f"http://localhost:{PUERTO}{ruta}", "--quiet", "--only-categories=performance", "--output=json", f"--output-path={salida}", "--chrome-flags=--headless=new --no-sandbox", limite=300)
        if not salida.exists():
            return FALLA, f"Lighthouse no terminó: {error[-200:]}"
        a = json.loads(salida.read_text(encoding="utf-8"))["audits"]
        lcp, cls, tbt = (a[k]["numericValue"] for k in ("largest-contentful-paint", "cumulative-layout-shift", "total-blocking-time"))
        bien = bien and lcp <= 2500 and cls <= 0.1
        partes.append(f"{nombre}: LCP {lcp / 1000:.2f} s, CLS {cls:.3f}, bloqueo {tbt:.0f} ms")
    return bien, "; ".join(partes) + ". Simula un teléfono con red móvil lenta"


@prueba("CS-001", "INP de 200 ms o menos y datos de usuarios reales cada mes")
def _(ctx):
    return NO_VERIFICABLE, "El INP y el RUM se miden con visitas reales en producción, y el sistema todavía no tiene. Lighthouse mide el bloqueo como aproximación"


# ---------- CS-002 ----------

@prueba("CS-002", "El contrato OpenAPI está en el repositorio y pasa el linter Spectral")
def _(ctx):
    if ctx["rapido"]:
        return NO_VERIFICABLE, "Se omitió con --rapido"
    codigo, salida, error = correr("npx", "-y", "@stoplight/spectral-cli@6", "lint", "config/openapi.json", "--ruleset", "auditoria/spectral.yaml", "--fail-severity", "warn")
    return codigo == 0, f"config/openapi.json versión {CONTRATO['info']['version']}, {len(CONTRATO['paths'])} rutas. {(salida or error).splitlines()[-1][:200]}"


@prueba("CS-002", "oasdiff bloquea un cambio que rompe el contrato")
def _(ctx):
    if ctx["rapido"]:
        return NO_VERIFICABLE, "Se omitió con --rapido"
    roto = copy.deepcopy(CONTRATO)
    del roto["paths"]["/services"]
    with tempfile.TemporaryDirectory() as d:
        for nombre, dato in (("base.json", CONTRATO), ("roto.json", roto)):
            Path(d, nombre).write_text(json.dumps(dato), encoding="utf-8")
        comun = ("docker", "run", "--rm", "-v", f"{d}:/s:ro", "tufin/oasdiff:latest", "breaking", "/s/base.json")
        igual, _, e1 = correr(*comun, "/s/base.json", "--fail-on", "ERR")
        malo, salida, e2 = correr(*comun, "/s/roto.json", "--fail-on", "ERR")
    detecta = malo == 1 and "/services" in salida
    return igual == 0 and detecta, "Sin cambios pasa; al quitar /services a propósito, falla. El pipeline compara cada cambio con la rama main" if igual == 0 and detecta else (e1 or e2 or salida)[-200:]


@prueba("CS-002", "Las respuestas reales coinciden con el contrato")
def _(ctx):
    mal, vistas = [], 0
    ids = {"services": ctx["servicio"]["id"], "products": ctx["producto"]["id"], "routines": ctx["rutina"]["id"], "meal-plans": ctx["plan"]["id"], "accesses": ctx["acceso"]["id"]}
    for ruta, ops in CONTRATO["paths"].items():
        if "get" not in ops or ruta == "/events":
            continue
        real = ruta
        if "{id}" in ruta:
            recurso = ruta.split("/")[1]
            lista = ctx["nav"].api("GET", "/" + recurso)[1]
            if not lista and recurso not in ids:
                continue
            real = ruta.replace("{id}", str(ids.get(recurso) or lista[0]["id"]))
        estado, dato, _ = ctx["nav"].api("GET", real)
        vistas += 1
        dif = contra_esquema(dato, ops["get"]["responses"]["200"]["content"]["application/json"]["schema"], real)
        if estado != 200 or dif:
            mal.append(f"{real}: {estado} {dif[:2]}")
    return not mal and vistas >= 15, f"{vistas} rutas de lectura comparadas campo por campo, sin diferencias" if not mal else "; ".join(mal[:4])


def escuchar(nav, hasta, ultimo=None, limite=12):
    """Abre el canal SSE y devuelve (segundos desde 'hasta["inicio"]', id) del primer cambio de productos"""
    c = http.client.HTTPConnection("127.0.0.1", PUERTO, timeout=limite)
    h = {"Cookie": "; ".join(f"{k}={v}" for k, v in nav.cookies.items())}
    if ultimo is not None:
        h["Last-Event-ID"] = str(ultimo)
    c.request("GET", API + "/events", headers=h)
    r = c.getresponse()
    evento, numero = {}, None
    try:
        while True:
            linea = r.readline().decode().strip()
            if linea.startswith("id:"):
                numero = int(linea[3:])
                hasta["ultimo"] = numero
            elif linea.startswith("event: ready"):
                hasta["listo"].set()
            elif linea.startswith("data:") and "products" in linea:
                return time.time() - hasta["inicio"], numero
    finally:
        c.close()


@prueba("CS-002", "Un aviso SSE llega en menos de 2 s y no se pierde al cortar la conexión")
def _(ctx):
    p = ctx["producto"]
    mover = lambda: ctx["nav"].api("POST", f"/products/{p['id']}/movements", {"type": "restock", "quantity": 1})[0]
    tiempos = []
    for _ in range(3):
        hasta = {"listo": threading.Event(), "inicio": 0}
        with ThreadPoolExecutor() as hilo:
            f = hilo.submit(escuchar, ctx["nav"], hasta)
            hasta["listo"].wait(5)
            time.sleep(0.3)
            hasta["inicio"] = time.time()
            assert mover() == 201
            tiempos.append(f.result()[0])
    # La conexión ya está cortada. Ocurre un cambio y se reconecta con el último número recibido
    ultimo = hasta["ultimo"]
    mover()
    _, numero = escuchar(ctx["nav"], {"listo": threading.Event(), "inicio": time.time()}, ultimo)
    return max(tiempos) < 2 and numero > ultimo, f"Tres avisos: {', '.join(f'{t:.2f} s' for t in tiempos)}. Al reconectar recibió el evento {numero}, ocurrido mientras estaba desconectado"


@prueba("CS-002", "Los errores usan Problem Details (RFC 9457)")
def _(ctx):
    n, mal = ctx["nav"], []
    casos = {
        401: Navegador().api("GET", "/services"), 404: n.api("GET", "/services/2147483647"), 405: n.api("DELETE", "/services"),
        415: n.api("POST", "/services", crudo=b"a=1", cabeceras={"Content-Type": "text/plain"}),
        400: n.api("POST", "/services", crudo=b"{", cabeceras={"Content-Type": "application/json"}), 422: n.api("POST", "/services", {})
    }
    for esperado, (estado, cuerpo, cab) in casos.items():
        if estado != esperado or "application/problem+json" not in cab.get("content-type", "") or contra_esquema(cuerpo, ESQUEMAS["Problem"]) or cuerpo["status"] != esperado:
            mal.append(f"{esperado}: {estado} {cuerpo}")
    return not mal, f"Códigos {', '.join(map(str, sorted(casos)))} con el formato correcto" if not mal else "; ".join(mal)


@prueba("CS-002", "Cada petición se sigue de un nodo al otro con traceparent")
def _(ctx):
    traza = "00-" + os.urandom(16).hex() + "-" + os.urandom(8).hex() + "-01"
    vuelta = ctx["nav"].api("GET", "/services", cabeceras={"traceparent": traza})[2].get("traceparent")
    time.sleep(1)
    _, registro, _ = correr("docker", "compose", "logs", "--no-color", "--tail", "50", "servidor")
    linea = next((l for l in registro.splitlines() if traza in l), "")
    return vuelta == traza and f"cliente={CLIENTE}" in linea, f"El identificador {traza[3:19]}… salió por el nodo cliente y quedó en el registro del servidor" if linea else "No apareció en el registro del servidor"


@prueba("CS-002", "Las lecturas usan la caché estándar de HTTP")
def _(ctx):
    etiqueta = ctx["nav"].api("GET", "/services")[2].get("etag")
    estado = ctx["nav"].api("GET", "/services", cabeceras={"If-None-Match": etiqueta})[0]
    return estado == 304, f"Con la misma ETag el servidor responde {estado}, sin repetir los datos"


@prueba("CS-002", "Pruebas Pact con la app móvil y un socio")
def _(ctx):
    return NO_APLICA, "El gimnasio no tiene app móvil ni socios que consuman la API. Su único consumidor es la web"


# ---------- CS-003 ----------

@prueba("CS-003", "Sesión en memoria con afinidad: reemplazado por CS-004, no debe usarse")
def _(ctx):
    conf = Path("docker/cliente/nginx.conf").read_text(encoding="utf-8")
    afinidad = re.findall(r"ip_hash|sticky|\bhash\s", conf)
    return (NO_APLICA if not afinidad else FALLA), "ADR reemplazado. Se comprobó que no hay afinidad de sesión en el nodo cliente" if not afinidad else f"Quedó afinidad: {afinidad}"


# ---------- CS-004 ----------

@prueba("CS-004", "Ningún archivo usa sesiones del servidor")
def _(ctx):
    archivos = list(codigo_fuente())
    mal = [str(p) for p, t in archivos if re.search(r"session_\w+\s*\(|\$_SESSION", t)]
    cookies = [c for c in ctx["nav"].cookies if c not in ("access_token", "refresh_token")]
    return not mal and not cookies, f"{len(archivos)} archivos PHP revisados. Solo existen las cookies de los tokens" if not mal and not cookies else f"Usan sesión: {mal} {cookies}"


@prueba("CS-004", "Se rechazan tokens falsos, alterados, vencidos o de otra audiencia")
def _(ctx):
    bueno = firmar_token({})
    h, p, f = bueno.split(".")
    cambiado = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))) | {"sub": "2"}
    casos = {
        "alg none": firmar_token({}, "none"), "firma alterada": f"{h}.{p}.{('A' if f[0] != 'A' else 'B') + f[1:]}",
        "datos cambiados": f"{h}.{b64(json.dumps(cambiado).encode())}.{f}", "vencido": firmar_token({"exp": int(time.time()) - 1}),
        "otra audiencia": firmar_token({"aud": "otra-app"}), "otro emisor": firmar_token({"iss": "otro"}), "vacío": ""
    }
    probar = lambda t: Navegador().api("GET", "/services", cabeceras={"Authorization": "Bearer " + t})[0]
    control, estados = probar(bueno), {k: probar(t) for k, t in casos.items()}
    return control == 200 and set(estados.values()) == {401}, f"Token correcto: {control}. " + ", ".join(f"{k}: {v}" for k, v in estados.items())


@prueba("CS-004", "Un token de renovación reutilizado revoca toda su familia")
def _(ctx):
    n = Navegador()
    n.entrar()
    viejo = n.cookies["refresh_token"]
    primera = n.api("POST", "/auth/refresh")[0]
    nuevo, acceso = n.cookies["refresh_token"], n.cookies["access_token"]
    eliminar = lambda: Navegador().api("DELETE", "/services/2147483647", cabeceras={"Authorization": "Bearer " + acceso})[0]
    antes = eliminar()  # Pasa el control de identidad y responde 404 porque ese servicio no existe
    robo = Navegador().api("POST", "/auth/refresh", {"refresh_token": viejo})[0]
    dueno = Navegador().api("POST", "/auth/refresh", {"refresh_token": nuevo})[0]
    borrar = eliminar()
    return (primera, antes, robo, dueno, borrar) == (200, 404, 401, 401, 401), f"Primer uso {primera}, reutilizado {robo}, el siguiente de la familia {dueno}. Eliminar con ese acceso pasó de {antes} (no existe) a {borrar} (revocado)"


@prueba("CS-004", "El token de acceso vive 10 minutos o menos")
def _(ctx):
    cuerpo = ctx["nav"].cookies["access_token"].split(".")[1]
    d = json.loads(base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4)))
    return 0 < d["exp"] - d["iat"] <= 600, f"Dura {(d['exp'] - d['iat']) // 60} minutos"


@prueba("CS-004", "Los tokens viajan en cookies HttpOnly, Secure y SameSite, no en localStorage")
def _(ctx):
    n = Navegador()
    n.entrar()
    mal = [c.split("=")[0] for c in n.ultimas if not all(a in c.lower() for a in ("httponly", "secure", "samesite=strict"))]
    js = "".join(p.read_text(encoding="utf-8") for p in Path("public/assets/js").glob("*.js"))
    fuga = re.findall(r"access_token|refresh_token|document\.cookie", js)
    return len(n.ultimas) == 2 and not mal and not fuga, "Las dos cookies tienen los tres atributos y el JavaScript nunca toca los tokens" if not mal and not fuga else f"{mal} {fuga}"


@prueba("CS-004", "Cerrar sesión bloquea al momento las operaciones delicadas")
def _(ctx):
    n = Navegador()
    n.entrar()
    acceso = n.cookies["access_token"]
    h = {"Authorization": "Bearer " + acceso}
    antes = Navegador().api("DELETE", "/services/2147483647", cabeceras=h)[0]
    salida = n.api("POST", "/auth/logout")[0]
    borrar = Navegador().api("DELETE", f"/services/{ctx['servicio']['id']}", cabeceras=h)[0]
    sigue = ctx["nav"].api("GET", f"/services/{ctx['servicio']['id']}")[0]
    return (antes, salida, borrar, sigue) == (404, 204, 401, 200), f"Después de salir, eliminar con el token anterior responde {borrar} y el registro sigue ahí"


@prueba("CS-004", "Caos: se apaga una instancia durante la carga y nadie pierde la sesión")
def _(ctx):
    codigo, _, error = correr("docker", "compose", "--profile", "auditoria", "up", "-d", "--build", "replica", limite=600)
    if codigo:
        return FALLA, error[-200:]
    try:
        for _ in range(30):
            if en_nodo("cliente", f"curl -s -o /dev/null --max-time 2 http://{SERVIDOR}:8081/tienda")[0] == 0:
                break
            time.sleep(1)
        usuarios = []
        for _ in range(5):
            n = Navegador()
            n.entrar()
            usuarios.append(n)
        tokens = " ".join(u.cookies["access_token"] for u in usuarios)
        # Reparte las peticiones entre las dos instancias. Si una no contesta, prueba la otra
        guion = f"""
pedir() {{ curl -s -o /dev/null -w '%{{http_code}}' --max-time 3 -H "Authorization: Bearer $2" http://{SERVIDOR}:$1/api/v1/services; }}
i=0
while [ $i -lt 60 ]; do for t in {tokens}; do
  if [ $((i % 2)) = 0 ]; then a=8081; b=80; else a=80; b=8081; fi
  c=$(pedir $a $t); if [ "$c" = 000 ]; then c=$(pedir $b $t); echo "$c otra"; else echo "$c $a"; fi
done; i=$((i+1)); done"""
        with ThreadPoolExecutor() as hilo:
            f = hilo.submit(en_nodo, "cliente", "sh -s", guion)
            time.sleep(1.5)
            correr("docker", "compose", "--profile", "auditoria", "kill", "replica")
            lineas = f.result()[1].splitlines()
        renovadas = sum(u.api("POST", "/auth/refresh")[0] == 200 for u in usuarios)
    finally:
        correr("docker", "compose", "--profile", "auditoria", "rm", "-sf", "replica")
    total, bien = len(lineas), sum(l.startswith("200") for l in lineas)
    antes, pasaron = sum(l.endswith("8081") for l in lineas), sum(l.endswith("otra") for l in lineas)
    return total == 300 and bien == total and antes > 0 and pasaron > 0 and renovadas == 5, f"{bien} de {total} peticiones de 5 usuarios respondieron 200. La instancia apagada atendió {antes}; después, {pasaron} pasaron a la otra. Renovaron su sesión {renovadas} de 5"


# ---------- CS-005 ----------

def dato_valido(esquema, ctx):
    d = {}
    for campo, r in esquema["properties"].items():
        if campo == "member_id":
            d[campo] = ctx["miembro"]
        elif "enum" in r:
            d[campo] = r["enum"][0]
        else:
            d[campo] = "Prueba" if r["type"] == "string" else r["minimum"] + 1
    return d


def datos_hostiles(esquema, ctx):
    """Parte de un dato correcto y rompe una regla a la vez"""
    base = dato_valido(esquema, ctx)
    for campo, r in esquema["properties"].items():
        if campo in esquema["required"]:
            yield f"sin {campo}", {k: v for k, v in base.items() if k != campo}
            yield f"{campo} nulo", base | {campo: None}
        yield f"{campo} arreglo", base | {campo: ["x"]}
        if r["type"] == "string":
            yield f"{campo} largo", base | {campo: "x" * (r.get("maxLength", 50) + 1)}
            yield f"{campo} número", base | {campo: 5}
        else:
            yield f"{campo} texto", base | {campo: "1 OR 1=1"}
            yield f"{campo} bajo", base | {campo: r["minimum"] - 1}
            yield f"{campo} alto", base | {campo: r["maximum"] + 1}
            yield f"{campo} lógico", base | {campo: True}
            yield f"{campo} decimal", base | {campo: r["minimum"] + 1.005}
    yield "campo inventado", base | {"is_admin": True}


def huella():
    """Cada cambio en las tablas deja un evento, así que si este número no cambia no cambió nada"""
    return sql("SELECT (SELECT COALESCE(MAX(id), 0) FROM events) || '-' || (SELECT COUNT(*) FROM stock_movements)")


@prueba("CS-005", "Cliente hostil: la API rechaza datos inválidos sin modificar nada")
def _(ctx):
    antes, total, mal, operaciones = huella(), 0, [], 0
    ids = {"services": ctx["servicio"]["id"], "products": ctx["producto"]["id"], "routines": ctx["rutina"]["id"], "meal-plans": ctx["plan"]["id"], "lockers": sql("SELECT MIN(id) FROM lockers")}
    for ruta, ops in CONTRATO["paths"].items():
        for metodo, op in ops.items():
            if "requestBody" not in op or ruta.startswith("/auth"):
                continue
            operaciones += 1
            esquema = ESQUEMAS[op["requestBody"]["content"]["application/json"]["schema"]["$ref"].rsplit("/", 1)[1]]
            real = ruta.replace("{id}", str(ids.get(ruta.split("/")[1], 1)))
            for nombre, dato in datos_hostiles(esquema, ctx):
                total += 1
                estado, cuerpo, _ = ctx["nav"].api(metodo.upper(), real, dato)
                if estado not in (400, 422) or not cuerpo.get("errors"):
                    mal.append(f"{metodo} {real} {nombre}: {estado}")
    igual = huella() == antes
    return not mal and igual and total > 100, f"{total} peticiones inválidas contra {operaciones} operaciones: todas con 400 o 422, indicando el campo, y la base sin cambios" if not mal and igual else f"{len(mal)} aceptadas: {mal[:4]}; base igual: {igual}"


@prueba("CS-005", "Cliente hostil: los formularios tampoco se pueden saltar")
def _(ctx):
    n, antes, mal = ctx["nav"], huella(), []
    _, _, pagina = n.pedir("GET", "/index.php?controller=service&action=create")
    token = re.search(r'csrf_token" value="([^"]+)"', pagina).group(1)
    rutas = ["member", "class", "payment", "locker", "service", "routine", "mealplan", "access", "product"]
    for c in rutas:
        u = f"/index.php?controller={c}&action=store"
        for nombre, esperado, pedido in (
            ("datos malos", 422, lambda: n.pedir("POST", u, form={"csrf_token": token, "name": "", "price": "-1", "capacity": "0", "member_id": "abc", "amount": "-5"})),
            ("sin token", 403, lambda: n.pedir("POST", u, form={"name": "x"})), ("por GET", 405, lambda: n.pedir("GET", u)),
            ("sin iniciar sesión", 302, lambda: Navegador().pedir("POST", u, form={"name": "x"}))):
            estado = pedido()[0]
            if estado != esperado:
                mal.append(f"{c} {nombre}: {estado}")
    igual = huella() == antes
    return not mal and igual, f"{len(rutas)} módulos: datos malos 422, sin token 403, por GET 405 y sin sesión al inicio. La base quedó igual" if not mal and igual else f"{mal[:6]}; base igual: {igual}"


@prueba("CS-005", "Las reglas de negocio se revisan en el servidor")
def _(ctx):
    n, p = ctx["nav"], ctx["producto"]
    casos = {
        "vender más de lo que hay": ("POST", f"/products/{p['id']}/movements", {"type": "sale", "quantity": 1000}),
        "entrar dos veces": ("POST", "/accesses", {"member_id": ctx["miembro"]}),
        "entra un miembro suspendido": ("POST", "/accesses", {"member_id": ctx["suspendido"]}),
        "segundo plan para un miembro": ("POST", "/meal-plans", {"member_id": ctx["miembro"], "name": "Otro", "goal": "maintain", "daily_calories": 2000}),
        "plan para quien no existe": ("POST", "/meal-plans", {"member_id": 2147483647, "name": "Otro", "goal": "maintain", "daily_calories": 2000}),
        "código de producto repetido": ("POST", "/products", {k: p[k] for k in ("code", "name", "category", "price")})
    }
    antes = huella()
    estados = {k: n.api(*v)[0] for k, v in casos.items()}
    igual = huella() == antes
    return set(estados.values()) == {422} and igual, "Rechazados con 422 y sin cambios en la base: " + ", ".join(casos) if set(estados.values()) == {422} and igual else f"{estados}; base igual: {igual}"


@prueba("CS-005", "Concurrencia: la última unidad se vende una sola vez")
def _(ctx):
    n = ctx["nav"]
    _, p, _ = n.api("POST", "/products", {"code": "AUD-" + os.urandom(3).hex(), "name": "Última unidad", "category": "drink", "price": 1})
    try:
        n.api("POST", f"/products/{p['id']}/movements", {"type": "restock", "quantity": 1})
        barrera = threading.Barrier(30)

        def vender(_):
            copia = Navegador()
            copia.cookies = dict(n.cookies)
            barrera.wait()
            return copia.api("POST", f"/products/{p['id']}/movements", {"type": "sale", "quantity": 1})[0]
        with ThreadPoolExecutor(30) as hilos:
            estados = list(hilos.map(vender, range(30)))
        quedan = n.api("GET", f"/products/{p['id']}")[1]["stock"]
        ventas = int(sql(f"SELECT COUNT(*) FROM stock_movements WHERE product_id = {int(p['id'])} AND type = 'sale'"))
    finally:
        n.api("DELETE", f"/products/{p['id']}")
    return estados.count(201) == 1 and estados.count(422) == 29 and quedan == 0 and ventas == 1, f"30 ventas simultáneas: {estados.count(201)} aceptada, {estados.count(422)} rechazadas, quedan {quedan} unidades y hay {ventas} venta registrada"


@prueba("CS-005", "Las reglas del navegador salen del mismo contrato")
def _(ctx):
    n, mal, campos = ctx["nav"], [], 0
    paginas = [f"{c}&action=create" for c in ("member", "class", "payment", "locker", "service", "routine", "mealplan", "product")]
    paginas += [f"routine&action=show&id={ctx['rutina']['id']}", f"mealplan&action=show&id={ctx['plan']['id']}", f"product&action=show&id={ctx['producto']['id']}", "access&action=index"]
    for pagina in paginas:
        _, _, t = n.pedir("GET", "/index.php?controller=" + pagina)
        encontrados = re.findall(r'<(?:input|select|textarea)\b[^>]*data-schema="[^"]+"[^>]*>', t)
        if not encontrados:
            mal.append(f"{pagina}: sin reglas")
        for etiqueta in encontrados:
            a = {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', etiqueta)}
            nombre, campo = a["data-schema"].split(".")
            regla = ESQUEMAS[nombre]["properties"][campo]
            campos += 1
            esperado = {}
            if "enum" not in regla and regla.get("format") != "date":
                if regla["type"] == "string":
                    esperado["maxlength"] = str(regla["maxLength"])
                    if "pattern" in regla:
                        esperado["pattern"] = regla["pattern"].strip("^$")
                else:
                    esperado |= {"min": str(regla["minimum"]), "max": str(regla["maximum"])}
            if campo in ESQUEMAS[nombre]["required"]:
                esperado["required"] = ""
            mal += [f"{nombre}.{campo} {k}: {a.get(k)} en vez de {v}" for k, v in esperado.items() if a.get(k) != v]
    return not mal and campos >= 35, f"{campos} campos en {len(paginas)} pantallas con los mismos límites que config/openapi.json" if not mal else "; ".join(mal[:5])


# ---------- CS-006 ----------

@prueba("CS-006", "Inferencia de IA: ADR en estado «proposed»")
def _(ctx):
    texto = "".join(t for _, t in codigo_fuente()) + "".join(p.read_text(encoding="utf-8") for p in Path("public/assets/js").glob("*.js")) + Path("composer.json").read_text(encoding="utf-8")
    hay = re.findall(r"openai|anthropic|onnx|tensorflow|webgpu|transformers|gemini", texto, re.I)
    return (NO_APLICA if not hay else FALLA), "Es una propuesta pendiente de experimento. Se comprobó que el sistema no usa IA en ningún nodo" if not hay else f"Hay restos de IA: {set(hay)}"


# ---------- Preparación, limpieza e informe ----------

def preparar(ctx):
    sql("DELETE FROM members WHERE email LIKE '%@auditoria.test'; DELETE FROM products WHERE code LIKE 'AUD-%'; DELETE FROM services WHERE name LIKE 'Auditoría %'; DELETE FROM routines WHERE name LIKE 'Auditoría %'")
    n = ctx["nav"] = Navegador()
    estado = n.entrar()[0]
    if estado != 200:
        sys.exit(f"No se pudo iniciar sesión ({estado}). ¿Están encendidos los nodos y la clave de .env es la correcta?")
    for clave, situacion in (("miembro", "active"), ("suspendido", "suspended")):
        ctx[clave] = int(sql(f"INSERT INTO members (name, email, status) VALUES ('Auditoría temporal', '{clave}@auditoria.test', '{situacion}') RETURNING id"))
    marca = os.urandom(3).hex()

    def crear(ruta, dato):
        estado, cuerpo, _ = n.api("POST", ruta, dato)
        assert estado == 201, (ruta, estado, cuerpo)
        return cuerpo
    ctx["servicio"] = crear("/services", {"name": f"Auditoría {marca}", "price": 10.5, "duration_minutes": 30, "status": "active"})
    ctx["producto"] = crear("/products", {"code": "AUD-" + marca, "name": "Producto de auditoría", "category": "drink", "price": 7.25})
    ctx["rutina"] = crear("/routines", {"name": f"Auditoría {marca}", "goal": "strength", "level": "beginner"})
    crear(f"/routines/{ctx['rutina']['id']}/exercises", {"name": "Remo", "sets": 3, "reps": 10, "rest_seconds": 60})
    ctx["plan"] = crear("/meal-plans", {"member_id": ctx["miembro"], "name": "Auditoría", "goal": "maintain", "daily_calories": 2000})
    crear(f"/meal-plans/{ctx['plan']['id']}/meals", {"day": "monday", "meal_type": "lunch", "description": "Arroz", "calories": 500})
    ctx["acceso"] = crear("/accesses", {"member_id": ctx["miembro"]})


def limpiar(ctx):
    n = ctx["nav"]
    for ruta, clave in (("services", "servicio"), ("products", "producto"), ("routines", "rutina")):
        if clave in ctx:
            n.api("DELETE", f"/{ruta}/{ctx[clave]['id']}")
    sql("DELETE FROM members WHERE email LIKE '%@auditoria.test'")


TITULOS = {
    "NODOS": ("Arquitectura en dos nodos", "requisito"), "CS-001": ("Renderizado en el servidor con hidratación selectiva", "accepted"),
    "CS-002": ("API REST con OpenAPI y eventos SSE", "accepted"), "CS-003": ("Sesión en memoria con afinidad", "superseded by CS-004"),
    "CS-004": ("Servidor sin estado con tokens de vida corta", "accepted"), "CS-005": ("El servidor es la autoridad de validación", "accepted"),
    "CS-006": ("Inferencia de IA en el servidor", "proposed")
}
SESION = [
    ("¿Qué se usa?", "Usuario y contraseña propios del sistema, más dos tokens. No se usa Google ni otro servicio externo, y tampoco las sesiones de PHP."),
    ("¿Dónde está la contraseña?", "En la base solo se guarda su huella, hecha con `password_hash` de PHP. La primera cuenta se crea con los datos del archivo `.env`, que no se sube al repositorio."),
    ("Token de acceso", "Es un JWT firmado con HMAC-SHA256 que dura 10 minutos. El servidor revisa la firma, el vencimiento, quién lo emitió y para quién es. No necesita recordar al usuario ni consultar la base."),
    ("Token de renovación", "Es un código al azar que dura hasta 8 horas y sirve una sola vez. Al usarlo se entregan dos tokens nuevos. Si alguien usa uno repetido, se cierra esa sesión completa."),
    ("¿Dónde viajan?", "En cookies HttpOnly, Secure y SameSite. El JavaScript de la página no las puede leer."),
    ("¿Qué pasa al salir?", "Ya no se puede renovar ni eliminar nada con esos tokens. El de acceso todavía puede leer o guardar hasta que vence, 10 minutos como máximo. CS-004 acepta esa espera."),
    ("¿Por qué así?", "Porque lo pide CS-004. Como el servidor no guarda sesiones, cualquier copia suya puede atender a cualquier usuario. La prueba de caos lo demuestra."),
]
NO_APLICAN = [
    ("CS-003, sesión en memoria", "El propio documento lo marca como «superseded by CS-004», es decir, reemplazado. Los dos se contradicen: CS-003 guarda la sesión en el servidor y CS-004 lo prohíbe. Se cumple el vigente.", "Que no quede nada de la decisión anterior: ni sesiones de PHP ni afinidad en el nodo cliente."),
    ("CS-006, inferencia de IA", "Está en «proposed»: todavía no es una decisión aprobada. El documento pide antes un experimento de dos semanas con usuarios. Además trata de un asistente con IA, y el gimnasio no tiene ninguna función de ese tipo.", "Que el sistema no use IA en ningún nodo. Si algún día la usa, habría que cumplirlo."),
    ("Pruebas Pact, parte de CS-002", "Sirven para comprobar que la app móvil y las empresas socias entienden la API. El gimnasio no tiene ninguna de las dos. El resto de CS-002 sí aplica y cumple.", "Que las respuestas reales de la API coincidan con su contrato, campo por campo."),
    ("INP y usuarios reales, parte de CS-001", "No es que no aplique: no se puede verificar todavía. Son medidas que salen de visitas reales durante un mes, y el sistema no está publicado.", "La velocidad de carga con Lighthouse, que simula un teléfono."),
]
DIFERENCIAS = [
    ("CS-001", "Los ADR describen una tienda en línea, pero el gimnasio no cobra por internet. Por eso no hay carrito ni pantalla de pago pública que medir."),
    ("CS-004", "El ADR deja los tokens en manos de un servidor OAuth 2.0 / OpenID Connect aparte. Aquí los emite el mismo nodo servidor, con una clave que sale de una variable de entorno. Falta la rotación automática de esa clave."),
    ("CS-004", "En la prueba de caos siempre se apaga la segunda instancia. La principal comparte red con la base de datos, y apagarla sería apagar el nodo entero."),
    ("CS-005", "Un día repetido en la dieta, el límite de existencias y otras reglas que dependen de la base no están en el contrato. Solo las revisa el servidor, como pide el ADR."),
]


def veredicto(adr):
    e = [r[2] for r in resultados if r[0] == adr]
    if FALLA in e:
        return FALLA
    return CUMPLE if CUMPLE in e else e[0]


def escribir(ctx, inicio, fin):
    _, commit, _ = correr("git", "rev-parse", "--short", "HEAD")
    _, cambios, _ = correr("git", "status", "--porcelain", "--", "config", "models", "controllers", "views", "public", "docker", "docker-compose.yml", "database")
    version = commit + (" con cambios sin guardar" if cambios else "")
    cuenta = {s: sum(r[2] == s for r in resultados) for s in (CUMPLE, FALLA, NO_APLICA, NO_VERIFICABLE)}
    f = lambda d: d.strftime("%d/%m/%Y %H:%M:%S")
    frase = "La solución cumple los ADR vigentes del estilo." if not cuenta[FALLA] else f"Hay {cuenta[FALLA]} comprobaciones que no cumplen."
    frase += f" Pasaron {cuenta[CUMPLE]} comprobaciones, {cuenta[NO_APLICA]} no aplican. Sin verificar, porque necesitan usuarios reales: {cuenta[NO_VERIFICABLE]}." if not ctx["rapido"] else " Fue una corrida rápida: faltan Lighthouse, Spectral y oasdiff."
    t = ["# Informe de auditoría de los ADR Cliente-Servidor", "", "Sistema de Gestión de Gimnasio", "", "| Dato | Valor |", "|---|---|",
         f"| Inicio | {f(inicio)} (hora de Ecuador) |", f"| Fin | {f(fin)} (hora de Ecuador) |", f"| Integrante | {ctx['integrante']} |",
         f"| Versión del código | {version} |", f"| Nodo 1, cliente | {CLIENTE} (Nginx) |", f"| Nodo 2, servidor | {SERVIDOR} (Apache, PHP y PostgreSQL) |", "", "## Resultado", "", frase, "",
         "| ADR | Decisión | Estado del ADR | Resultado |", "|---|---|---|---|"]
    t += [f"| {a} | {n} | {e} | **{veredicto(a)}** |" for a, (n, e) in TITULOS.items()]
    t += ["", "## Cómo se revisó", "", "Un programa (`auditoria/auditar.py`) hizo cada prueba contra los dos contenedores encendidos, siguiendo la sección «Confirmación» de cada ADR. "
          "Los ADR hablan de otros negocios (tienda, banca, logística), así que se revisó la misma decisión aplicada al gimnasio.", "",
          "- **CUMPLE**: se probó y pasó.", "- **NO CUMPLE**: se probó y falló.", "- **NO APLICA**: el ADR fue reemplazado, es una propuesta o habla de algo que el sistema no tiene.", "- **NO VERIFICABLE**: necesita datos que solo existen en producción.", "", "## Detalle"]
    for a, (n, _) in TITULOS.items():
        t += ["", f"### {a}. {n}", "", "| Hora | Comprobación | Resultado | Evidencia |", "|---|---|---|---|"]
        t += [f"| {h} | {c} | **{e}** | {ev.replace('|', '/').replace(chr(10), ' ')} |" for x, c, e, ev, h in resultados if x == a]
    t += ["", "## Cómo se inicia sesión", "", "| Pregunta | Respuesta |", "|---|---|"] + [f"| {a} | {b} |" for a, b in SESION]
    t += ["", "## Por qué hay puntos que no aplican", "", "Un «no aplica» no es una falla. Significa que ese punto no se le puede exigir a este sistema. Igual se revisó algo en cada uno:", "",
          "| Punto | Por qué | Qué se revisó de todos modos |", "|---|---|---|"] + [f"| {a} | {b} | {d} |" for a, b, d in NO_APLICAN]
    t += ["", "## Diferencias con los ADR", "", "No hacen fallar ninguna confirmación, pero conviene tenerlas claras:", ""] + [f"- **{a}**: {d}" for a, d in DIFERENCIAS]
    t += ["", "## Repetir la auditoría", "", "```", "docker compose up -d --build", "python auditoria/auditar.py", "```", ""]
    carpeta = Path("docs/auditoria")
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"informe-{inicio.strftime('%Y-%m-%d-%H%M')}.md"
    destino.write_text("\n".join(t), encoding="utf-8", newline="\n")
    print(f"\n{frase}\nInforme: {destino}")
    return cuenta[FALLA]


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser()
    a.add_argument("--integrante", default="Ricardo Fabian Espinosa Largo")
    a.add_argument("--rapido", action="store_true", help="omite Lighthouse, Spectral y oasdiff")
    o = a.parse_args()
    ctx, inicio = {"integrante": o.integrante, "rapido": o.rapido}, datetime.now(ECUADOR)
    preparar(ctx)
    try:
        for p in PRUEBAS:
            p(ctx)
    finally:
        limpiar(ctx)
    sys.exit(1 if escribir(ctx, inicio, datetime.now(ECUADOR)) else 0)


if __name__ == "__main__":
    main()
