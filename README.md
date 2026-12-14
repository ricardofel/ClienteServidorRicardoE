# Sistema de Gestión de Gimnasio

[![CI/CD Pipeline](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/ci-cd.yml)
[![Security Scan](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/security.yml/badge.svg)](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/security.yml)

Trabajo de Arquitectura de Software, UTPL. Una aplicación en PHP y PostgreSQL con la que se administra un gimnasio, repartida en dos nodos: uno recibe al navegador y el otro procesa y guarda los datos.

## Dónde está cada cosa

| Si buscas | Está en |
|---|---|
| El informe de auditoría de los ADR | [PDF](docs/auditoria/informe-2026-12-14-1607.pdf) o [versión para leer en GitHub](docs/auditoria/informe-2026-12-14-1607.md) |
| El programa que hace la auditoría | [auditoria/auditar.py](auditoria/auditar.py) |
| Los diagramas, todos en una página | [docs/INDICE.md](docs/INDICE.md) |
| Por qué se construyó así | [docs/decisiones-arquitectonicas.md](docs/decisiones-arquitectonicas.md) |
| Las specs de Casilleros | [docs/specs/](docs/specs/) |
| El contrato de la API | [config/openapi.json](config/openapi.json) |
| La configuración de los dos nodos | [docker-compose.yml](docker-compose.yml) y [docker/](docker/) |
| Las tablas y los datos de ejemplo | [database/schema.sql](database/schema.sql) |
| Las pruebas unitarias | [tests/](tests/) |
| El pipeline | [.github/workflows/](.github/workflows/) y sus [corridas](https://github.com/ricardofel/ClienteServidorRicardoE/actions) |

## Levantarlo

Necesitas Docker abierto y nada más.

1. Copia `.env.example` como `.env`. Llena `DB_PASS`, `ADMIN_PASS` y `JWT_KEY`, que debe tener al menos 32 caracteres.
2. En la raíz del proyecto:

```bash
docker compose up -d --build
```

3. Abre `http://localhost:8080` y entra con lo que pusiste en `ADMIN_USER` y `ADMIN_PASS`. Esa cuenta se crea en el primer inicio de sesión.

La tienda, `http://localhost:8080/tienda`, se ve sin cuenta.

¿Tenías la base de una versión anterior? Le faltan tablas. Se agregan con esto, desde Git Bash, Linux o macOS, y no toca lo que ya habías guardado:

```bash
docker compose exec -T base-datos sh -c 'psql -h localhost -U $POSTGRES_USER -d $POSTGRES_DB' < database/schema.sql
```

Para apagarlo, `docker compose down`. Si le agregas `-v` se borra también la base, y el próximo arranque empieza con los datos de ejemplo.

## Los dos nodos

| Nodo | IP | Qué corre ahí |
|---|---|---|
| Cliente | `172.28.0.10` | Nginx, los estilos y el JavaScript. Es el único con un puerto abierto hacia el PC |
| Servidor | `172.28.0.20` | Apache con PHP 8.1, y PostgreSQL 14 escuchando solo dentro del nodo |

El registro del servidor anota las dos IP en cada petición. Déjalo abierto en una consola mientras navegas:

```bash
docker compose logs -f servidor
```

```
cliente=172.28.0.10 servidor=172.28.0.20 "GET /tienda HTTP/1.0" 200 trace=00-...
```

También se puede tumbar el servidor para ver que el cliente sigue vivo y responde 502. La base usa la red de ese nodo, por eso se apagan y se encienden juntos:

```bash
docker compose stop servidor base-datos
docker compose start servidor base-datos
```

## Qué hace cada módulo

| Módulo | Qué permite | Regla que cuida el servidor |
|---|---|---|
| Miembros | Registrar, editar y eliminar | El email no se repite |
| Clases | Horarios, instructor y cupo | El cupo va de 1 a 1000 |
| Pagos | Registrar el pago de una membresía | El miembro y el tipo de membresía deben existir |
| Casilleros | Asignar, liberar y ver el historial | Un casillero por miembro, y solo si está activo |
| Servicios | Precio, duración y si está disponible | El nombre no se repite |
| Rutinas | Armar una rutina con sus ejercicios | Un ejercicio aparece una vez por rutina |
| Alimentación | Dieta semanal con el total de calorías por día | Un plan por miembro y una comida por horario |
| Accesos | Marcar entradas y salidas, ver quién está dentro | Nadie entra dos veces sin haber salido |
| Productos | Vender, reponer y mostrar en la tienda | Nunca se vende más de lo que hay |

El módulo Instructores venía a medias en el proyecto base y se quedó como estaba.

## Los ADR del estilo Cliente-Servidor

| ADR | Cómo se ve aquí |
|---|---|
| CS-001 | Las páginas llegan armadas desde el servidor. El JavaScript se encarga del filtro de la tienda, los avisos en vivo y unas ayudas en los formularios |
| CS-002 | API REST en `/api/v1`. Sus rutas se leen del contrato, y lo que no está ahí no se puede llamar. Los cambios se avisan por SSE en `/api/v1/events` |
| CS-003 | Lo reemplazó CS-004 |
| CS-004 | El servidor no guarda sesiones. Usa un token de 10 minutos y otro para renovarlo, que se gasta al usarlo |
| CS-005 | Las reglas de los datos salen del contrato. Con ellas valida el servidor y se arman los formularios |
| CS-006 | Sigue como propuesta, y el sistema no tiene IA |

Para repetir la auditoría hacen falta Python 3.9 o superior, Node.js y los nodos encendidos:

```bash
python auditoria/auditar.py
```

La primera vez descarga sus herramientas; después tarda menos de dos minutos. Crea sus propios datos de prueba y los borra al terminar. Cada corrida deja un informe nuevo en `docs/auditoria/`, con la fecha y la hora en el nombre.

## Los diagramas

Son de la primera entrega, la de Casilleros, y no se actualizaron con la ampliación. El de despliegue sigue valiendo tal cual, porque los nodos son los mismos. Los demás no muestran los cinco módulos nuevos ni el inicio de sesión.

| Diagrama | Imagen | Editable |
|---|---|---|
| Despliegue en dos nodos | [ver](docs/img/04-vista-fisica/despliegue-dos-nodos-en-docker.png) | [draw.io](docs/04-vista-fisica/despliegue-dos-nodos-en-docker.drawio) |
| Casos de uso del sistema | [ver](docs/img/05-escenarios/casos-uso-sistema-de-gestion-de-gimnasio.png) | [draw.io](docs/05-escenarios/casos-uso-sistema-de-gestion-de-gimnasio.drawio) |
| Casos de uso de Casilleros | [ver](docs/img/05-escenarios/casos-uso-gestionar-casilleros.png) | [draw.io](docs/05-escenarios/casos-uso-gestionar-casilleros.drawio) |
| Clases de Casilleros | [ver](docs/img/01-vista-logica/clases-modulo-casilleros.png) | [draw.io](docs/01-vista-logica/clases-modulo-casilleros.drawio) |
| Actividades: asignar y liberar | [ver](docs/img/02-vista-procesos/actividades-asignar-y-liberar-un-casillero.png) | [draw.io](docs/02-vista-procesos/actividades-asignar-y-liberar-un-casillero.drawio) |
| Secuencia: asignar un casillero | [ver](docs/img/05-escenarios/secuencia-cu-09-asignar-casillero.png) | [draw.io](docs/05-escenarios/secuencia-cu-09-asignar-casillero.drawio) |

## Cómo viaja una petición

1. El navegador pide una página a `localhost:8080`, que es el nodo cliente.
2. Si es un estilo o un script, Nginx lo entrega ahí mismo. Si no, pasa la petición al servidor.
3. `public/index.php` revisa el token de quien entra y busca el controlador que corresponde.
4. El controlador valida los datos y llama al modelo, que consulta PostgreSQL.
5. La vista arma el HTML y la respuesta vuelve por el mismo camino.

Las carpetas siguen el patrón MVC: `models/` habla con la base, `controllers/` decide y `views/` dibuja. En `config/` están la conexión, los tokens y el contrato.

## Pruebas y pipeline

Las pruebas unitarias corren dentro de Docker:

```bash
docker compose run --rm --build pruebas
```

En GitHub, cada cambio pasa por varias revisiones. Estas detienen el pipeline si encuentran algo:

- sintaxis de PHP
- funciones peligrosas, como `eval` o `system`
- consultas SQL con variables metidas en el texto
- datos impresos sin limpiar en las vistas nuevas
- errores en el script de la base
- pruebas unitarias
- la auditoría de los ADR, con los dos nodos levantados en GitHub

PHP_CodeSniffer y `composer audit` solo informan. Hay tres pasos heredados que salen en verde sin revisar, y conviene saberlo al leer una corrida:

- Snyk necesita una clave que este repositorio no tiene.
- PHPStan se detiene porque `phpstan.neon` usa opciones que su versión ya no acepta.
- TruffleHog está configurado para comparar con `main` y no logra ubicar esa rama, así que termina sin leer nada. Corrido a mano sobre todo el historial el 14 de diciembre, no encontró claves expuestas.

Para comprobar que las demás revisiones sirven se subieron errores a propósito en la rama `prueba-errores`, y [el pipeline los rechazó](https://github.com/ricardofel/ClienteServidorRicardoE/actions/runs/49077480143).

## Sin Docker

Hacen falta PHP 7.4 o superior con las extensiones `pdo_pgsql` y `mbstring`, y PostgreSQL 12 o superior.

Crea la base y carga las tablas:

```bash
psql -U postgres -c "CREATE DATABASE gimnasio_db;"
psql -U postgres -d gimnasio_db -f database/schema.sql
```

La configuración se lee de variables de entorno. En PowerShell:

```powershell
$env:DB_PASS = 'la clave de tu PostgreSQL'
$env:JWT_KEY = 'un texto al azar de 32 caracteres o más'
$env:ADMIN_USER = 'admin'
$env:ADMIN_PASS = 'la clave con la que vas a entrar'
```

En Linux o macOS es lo mismo con `export DB_PASS='...'`. Si tu conexión es distinta, cambia también `DB_HOST` (`localhost`), `DB_PORT` (`5432`), `DB_NAME` (`gimnasio_db`) o `DB_USER` (`postgres`).

En esa misma terminal, arranca la aplicación y abre `http://localhost:8000`:

```bash
php -S localhost:8000 -t public
```

Con XAMPP, WAMP o un Apache propio, el `DocumentRoot` tiene que apuntar a la carpeta `public/`. Dentro de una subcarpeta los enlaces no funcionan.

## Si algo falla

| Qué ves | Qué revisar |
|---|---|
| Error 502 | El servidor está apagado. `docker compose ps` lo confirma |
| Error de conexión a la base justo después de encender | Encendiste solo `servidor`. Usa `docker compose restart servidor` |
| `Falta DB_PASS`, `JWT_KEY` o `ADMIN_PASS` | No existe el `.env` o le falta esa línea |
| No acepta la clave que cambiaste en `.env` | `ADMIN_PASS` solo se lee al crear la primera cuenta |
| Error 500 en un módulo nuevo | La base es de una versión anterior. Aplica `database/schema.sql` como se explica arriba |

## Guías del curso

Las escribió el docente para el proyecto base y se conservan sin cambios. Algunas partes ya no coinciden con este código, por ejemplo las constantes de `config/database.php`, que ahora son variables de entorno.

- [GUIA_ESTUDIANTE.md](GUIA_ESTUDIANTE.md): el patrón MVC y cómo agregar un módulo
- [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md) e [INSTRUCCIONES_EJECUCION.md](INSTRUCCIONES_EJECUCION.md)
- [DEVSECOPS.md](DEVSECOPS.md): el pipeline original
- [DESPLIEGUE_DOS_NODOS.md](DESPLIEGUE_DOS_NODOS.md): los nodos en dos máquinas. Su Nginx no conoce `/api/v1` ni `/tienda`; para eso sirve de modelo [docker/cliente/nginx.conf](docker/cliente/nginx.conf)

## Autores

Proyecto base: Xavier Bustamante ([xavicrip](https://github.com/xavicrip)).
Casilleros, ampliación y auditoría: Ricardo Fabian Espinosa Largo ([ricardofel](https://github.com/ricardofel)).

Hecho con fines educativos.
