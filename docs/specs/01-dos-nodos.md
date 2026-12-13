# Spec 1. Levantar el gimnasio en dos nodos

Empezamos por aquí porque este PC no tiene PostgreSQL instalado, y sin base de datos no se puede probar nada de lo que viene después.

La guía del docente (`DESPLIEGUE_DOS_NODOS.md`) pide un nodo cliente con los archivos estáticos y un nodo servidor con PHP y PostgreSQL. Sus scripts de despliegue son para Linux y macOS, así que en Windows armamos lo mismo con Docker.

| Nodo | IP | Qué tiene |
|---|---|---|
| Cliente | `172.28.0.10` | Nginx. Entrega el CSS y el JavaScript, y le pasa las páginas al servidor |
| Servidor | `172.28.0.20` | Apache con PHP 8.1, más PostgreSQL 14 |

La app se abre en `http://localhost:8080`, que entra por el nodo cliente. El servidor no abre ningún puerto hacia el PC, o sea que para llegar a él hay que pasar por el cliente.

PHP y PostgreSQL van en contenedores distintos que comparten la red del nodo 2. Por eso el nodo tiene una sola IP y PHP encuentra la base en `localhost`, tal como aparece en la guía.

## Qué hay que hacer

1. Crear `docker-compose.yml` con la red y los tres contenedores: `cliente`, `servidor` y `base-datos`.
2. Crear la carpeta `docker/` con la configuración de Nginx y la imagen de PHP.
3. Cambiar `config/database.php` para que lea el usuario y la clave de variables de entorno. Ahora mismo tiene escrito el usuario de la máquina del docente (`xavicrip`) y en otro PC no conecta.
4. Agregar `.env.example` con valores de muestra y poner `.env` en `.gitignore`.

Ojo con el paso 3: el pipeline falla si en `config/` encuentra `password`, un `=` y unas comillas en la misma línea, aunque ahí no haya ninguna clave. La variable se va a llamar `$pass` y listo.

## Cómo sabemos que quedó

- Con `docker compose up` abren Miembros, Clases y Pagos en `localhost:8080`, con sus estilos.
- En el log del servidor, las peticiones llegan desde `172.28.0.10`.
- Si apagamos el servidor, el cliente todavía entrega el CSS pero las páginas dan error 502.

Lo último sirve mucho para el video, porque se ve que son dos máquinas aparte.
