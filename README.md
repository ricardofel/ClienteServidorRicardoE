# Sistema de Gestión de Gimnasio - Arquitectura Cliente-Servidor con MVC

[![CI/CD Pipeline](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/ci-cd.yml)
[![Security Scan](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/security.yml/badge.svg)](https://github.com/ricardofel/ClienteServidorRicardoE/actions/workflows/security.yml)

## 📋 Descripción

Aplicación web PHP que demuestra la arquitectura **Cliente-Servidor** utilizando el patrón **MVC** (Modelo-Vista-Controlador). El sistema permite gestionar miembros, clases, pagos, casilleros, servicios, rutinas de ejercicios, dietas semanales, accesos y productos de un gimnasio.

**Incluye pipeline completo de DevSecOps con GitHub Actions** para garantizar calidad de código, seguridad y despliegue automatizado.

## ▶️ Inicio rápido con Docker

Levanta el sistema en dos nodos, cada uno con su IP. Solo hace falta tener Docker abierto.

1. Copia `.env.example` como `.env` y llena `DB_PASS`, `JWT_KEY` (32 caracteres o más) y `ADMIN_PASS`.
2. Desde la raíz del proyecto, ejecuta:

```bash
docker compose up -d --build
```

3. Abre `http://localhost:8080` y entra con `ADMIN_USER` y `ADMIN_PASS`. La cuenta se crea sola la primera vez.

La tienda (`http://localhost:8080/tienda`) es pública y no pide iniciar sesión.

Si ya tenías la base de una versión anterior, agrega las tablas nuevas desde Git Bash, Linux o macOS:

```bash
docker compose exec -T base-datos sh -c 'psql -h localhost -U $POSTGRES_USER -d $POSTGRES_DB' < database/schema.sql
```

| Nodo | IP | Qué tiene |
|---|---|---|
| 1, cliente | `172.28.0.10` | Nginx con los estilos y el JavaScript. Es el único que abre un puerto hacia el PC |
| 2, servidor | `172.28.0.20` | Apache con PHP 8.1 y PostgreSQL |

Para ver cómo el servidor recibe las peticiones del cliente:

```bash
docker compose logs -f servidor
```

Para ver qué pasa cuando se cae el nodo 2, apágalo y vuelve a encenderlo. La base comparte su red, así que van siempre juntos:

```bash
docker compose stop servidor base-datos
docker compose start servidor base-datos
```

Para correr las pruebas:

```bash
docker compose run --rm --build pruebas
```

Para auditar si los dos nodos cumplen los ADR del estilo Cliente-Servidor (necesita Python 3.9 y Node.js):

```bash
python auditoria/auditar.py
```

El informe queda en `docs/auditoria/` con su fecha y hora. El pipeline corre la misma auditoría en cada cambio.

Para apagar todo, `docker compose down`. Los datos se conservan; con `docker compose down -v` se borran y la base vuelve a empezar con los ejemplos.

## 🧭 Decisiones del estilo Cliente-Servidor

| ADR | Cómo se aplica aquí |
|---|---|
| CS-001 | El servidor manda las páginas armadas. El JavaScript solo mueve el filtro de la tienda y los avisos en vivo |
| CS-002 | API REST en `/api/v1`, descrita en `config/openapi.json`, y avisos por SSE en `/api/v1/events` |
| CS-003 | Reemplazado por CS-004 |
| CS-004 | Sin sesiones de PHP: un token de 10 minutos y otro de renovación que sirve una sola vez |
| CS-005 | Las reglas viven en `config/openapi.json`. El servidor valida con ellas y los formularios las repiten en el navegador |
| CS-006 | Es una propuesta y el sistema no usa IA |

## 🏗️ Arquitectura

### Cliente-Servidor

- **CLIENTE**: Navegador web (HTML, CSS, JavaScript)
  - Presenta la interfaz de usuario
  - Captura datos del usuario
  - Envía peticiones HTTP al servidor
  - Recibe y muestra respuestas

- **SERVIDOR**: PHP + PostgreSQL
  - Procesa peticiones HTTP
  - Ejecuta lógica de negocio
  - Accede a la base de datos
  - Genera respuestas HTML

### Patrón MVC

- **Modelo (Models)**: Acceso a datos (base de datos)
- **Vista (Views)**: Presentación (HTML)
- **Controlador (Controllers)**: Lógica de negocio y coordinación

## 📁 Estructura del Proyecto

```
ClienteServidor/
├── auditoria/                 # Programa que revisa los ADR
├── config/
│   ├── openapi.json          # Contrato de la API y reglas de los datos
│   ├── Schema.php, Form.php  # Validan y arman formularios con ese contrato
│   ├── Auth.php, Csrf.php    # Tokens de identidad y de formularios
│   └── database.php          # Conexión a PostgreSQL
├── models/                    # Modelos - Acceso a datos
├── controllers/               # Controladores: uno por módulo, la API y la tienda
├── views/                     # Vistas: una carpeta por módulo
├── public/                    # Punto de entrada público
│   ├── index.php             # Router principal
│   └── assets/               # Estilos y JavaScript
├── database/
│   └── schema.sql            # Script de creación de base de datos
├── tests/                     # Pruebas (PHPUnit)
├── docker/                    # Configuración de los dos nodos
├── docker-compose.yml         # Levanta los dos nodos
├── docs/                      # Informes de auditoría, specs y diagramas de Casilleros
├── GUIA_ESTUDIANTE.md        # Guía paso a paso para estudiantes
└── README.md                 # Este archivo
```

## 🚀 Requisitos Previos

### Todos los Sistemas Operativos
- PHP 7.4 o superior
- PostgreSQL 12 o superior
- Extensión PDO de PHP habilitada

### Específico por Sistema
- **Linux/macOS**: Servidor web (Apache/Nginx) o PHP built-in server
- **Windows**: XAMPP, WAMP, o PHP built-in server

## 📦 Instalación sin Docker

### 1. Clonar o descargar el proyecto

```bash
cd ClienteServidor
```

### 2. Configurar la base de datos

`config/database.php` lee la conexión de variables de entorno, para que la clave no quede en el repositorio. Las que no definas usan el valor por defecto:

| Variable | Valor por defecto |
|---|---|
| `DB_HOST` | `localhost` |
| `DB_PORT` | `5432` |
| `DB_NAME` | `gimnasio_db` |
| `DB_USER` | `postgres` |
| `DB_PASS` | vacío |

**Linux/macOS:**
```bash
export DB_PASS='tu_contraseña'
```

**Windows (PowerShell):**
```powershell
$env:DB_PASS = 'tu_contraseña'
```

Hay que definirlas en la misma terminal donde se inicia el servidor. Las otras guías del proyecto todavía muestran las constantes que había antes en ese archivo.

### 3. Crear la base de datos

```bash
# Conectar a PostgreSQL
psql -U postgres

# Crear la base de datos
CREATE DATABASE gimnasio_db;

# Salir de psql
\q

# Ejecutar el script SQL
psql -U postgres -d gimnasio_db -f database/schema.sql
```

### 4. Configurar el servidor web

#### Opción A: Usar el script run.sh (Linux/macOS)

```bash
# Desde la raíz del proyecto
./run.sh
```

El script verifica automáticamente los requisitos e inicia el servidor.

#### Opción B: Servidor PHP built-in (Todos los sistemas)

**Linux/macOS:**
```bash
cd public
php -S localhost:8000
```

**Windows (PowerShell o CMD):**
```cmd
cd public
php -S localhost:8000
```

**Windows (XAMPP/WAMP):**
1. Copia el proyecto a `C:\xampp\htdocs\gimnasio` (o `C:\wamp64\www\gimnasio`)
2. Accede a: `http://localhost/gimnasio/public/index.php`

Accede a: `http://localhost:8000/index.php`

#### Opción B: Apache/Nginx (producción)

Configura el DocumentRoot de tu servidor web apuntando a la carpeta `public/`.

**Ejemplo para Apache (.htaccess en public/):**

```apache
RewriteEngine On
RewriteCond %{REQUEST_FILENAME} !-f
RewriteCond %{REQUEST_FILENAME} !-d
RewriteRule ^(.*)$ index.php [QSA,L]
```

## 🎯 Funcionalidades

### Gestión de Miembros
- Listar todos los miembros
- Crear nuevo miembro
- Editar miembro existente
- Eliminar miembro
- Validación de email único

### Gestión de Clases
- Listar todas las clases
- Crear nueva clase
- Editar clase existente
- Eliminar clase
- Información de horarios e instructores

### Gestión de Pagos
- Listar todos los pagos
- Registrar nuevo pago
- Relación con miembros y tipos de membresía
- Historial de pagos

### Gestión de Casilleros
- Listar los casilleros con su estado y quién los tiene
- Crear, editar y eliminar casilleros
- Asignar un casillero a un miembro activo y liberarlo
- Historial de uso de cada casillero
- Un casillero por miembro y un miembro por casillero, aunque lleguen dos peticiones a la vez

## 🔄 Flujo de Comunicación Cliente-Servidor

```
1. CLIENTE (Navegador)
   ↓ Envía petición HTTP (GET/POST)
   
2. SERVIDOR (public/index.php - Router)
   ↓ Interpreta URL y delega
   
3. CONTROLADOR (ej: MemberController)
   ↓ Procesa lógica y valida
   
4. MODELO (ej: Member)
   ↓ Ejecuta consultas SQL
   
5. BASE DE DATOS (PostgreSQL)
   ↓ Retorna resultados
   
6. MODELO → CONTROLADOR → VISTA
   ↓ Genera HTML
   
7. SERVIDOR → CLIENTE
   ↓ Envía respuesta HTML
   
8. CLIENTE (Navegador)
   ↓ Renderiza la página
```

## 🛠️ Tecnologías Utilizadas

- **Backend**: PHP 7.4+
- **Base de Datos**: PostgreSQL
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Patrón**: MVC (Modelo-Vista-Controlador)
- **Arquitectura**: Cliente-Servidor

## 📚 Guía para Estudiantes

Consulta `GUIA_ESTUDIANTE.md` para:
- Explicación detallada de la arquitectura Cliente-Servidor
- Explicación del patrón MVC
- Paso a paso para agregar nueva funcionalidad (ejemplo: Gestión de Instructores)
- Código completo para cada paso
- Ejercicios prácticos

## 🪟 Instalación en Windows

Si estás usando Windows, consulta `INSTALACION_WINDOWS.md` para:
- Instalación paso a paso de PHP y PostgreSQL
- Configuración con XAMPP/WAMP
- Solución de problemas comunes en Windows
- Instrucciones específicas para Windows

## 🔒 DevSecOps

El proyecto incluye un pipeline completo de DevSecOps con GitHub Actions:

- ✅ **Análisis de código**: PHP_CodeSniffer y PHPStan
- ✅ **Análisis de seguridad**: Búsqueda de vulnerabilidades y secretos
- ✅ **Pruebas de base de datos**: Validación automática del schema
- ✅ **Pruebas del módulo Casilleros**: PHPUnit contra PostgreSQL
- ✅ **Build automatizado**: Validación y generación de reportes
- ✅ **Deploy**: Pipeline de despliegue automatizado

Consulta `DEVSECOPS.md` para más detalles sobre el pipeline CI/CD.

## 🖥️ Despliegue en Dos Nodos

El proyecto puede desplegarse en dos nodos separados para demostrar claramente la arquitectura Cliente-Servidor:

- **NODO 1 (Cliente)**: Servidor web con HTML/CSS/JavaScript
- **NODO 2 (Servidor)**: PHP-FPM + PostgreSQL con la aplicación

Con Docker ya queda así (ver "Inicio rápido con Docker", más arriba). Consulta `DESPLIEGUE_DOS_NODOS.md` para hacerlo en dos máquinas.

## 🔒 Seguridad

- **Prepared Statements**: Previene SQL injection
- **Validación en Servidor**: Siempre validar datos en el servidor
- **Sanitización**: Uso de `htmlspecialchars()` para prevenir XSS
- **Validación de Email**: Verificación de formato y unicidad
- **Formularios**: Todo cambio va por POST con un token firmado, para evitar CSRF

## 📝 Notas de Desarrollo

- El código está comentado para facilitar el aprendizaje
- Los comentarios indican claramente qué parte es CLIENTE y qué parte es SERVIDOR
- Se sigue el patrón MVC estricto
- La validación se realiza tanto en cliente (UX) como en servidor (seguridad)

## 🐛 Solución de Problemas

### Error de conexión a la base de datos
- **Linux/macOS**: Verifica que PostgreSQL esté ejecutándose (`pg_isready`)
- **Windows**: Verifica el servicio PostgreSQL en "Services" (`services.msc`)
- Confirma las variables `DB_*` (ver la sección de instalación)
- Asegúrate de que la base de datos `gimnasio_db` exista
- **Windows**: Verifica que la extensión `pdo_pgsql` esté habilitada en `php.ini`

### Página en blanco
- Verifica los logs de PHP
- Asegúrate de que todas las rutas sean correctas
- Verifica permisos de archivos

### Estilos no se cargan
- Verifica que la ruta `/assets/css/style.css` sea accesible
- Confirma la configuración del servidor web
- **Windows**: Verifica que los archivos estén en la ruta correcta (rutas con barras `/` o `\`)

## 📄 Licencia

Este proyecto es educativo y está diseñado para fines de enseñanza.

## 👥 Autor

@xavicrip
---

**Para más información, consulta `GUIA_ESTUDIANTE.md`**

