# Spec 5. Pipeline y entrega

La tarea pide que el módulo pase por el pipeline DevSecOps y que en el video expliquemos los resultados de seguridad. El problema es que varias revisiones del pipeline hoy salen en verde sin haber revisado nada.

## Antes de subir código

Hay que activar Actions en el fork, desde la pestaña Actions de GitHub, y correr una vez "CI/CD Pipeline" tal como está. Esa corrida nos sirve para comparar el antes y el después.

## Qué arreglamos

| Revisión | Qué le pasa hoy | Cómo queda |
|---|---|---|
| Sintaxis de PHP | Si un archivo está roto, el paso igual termina bien | Falla de verdad |
| Consultas sin preparar | El comando `grep` da error y por eso nunca encuentra nada | Busca bien y marca solo consultas que metan variables |
| Funciones peligrosas | Confunde `execute()` con `exec()` y avisa de más | Busca la función exacta |
| Salidas sin limpiar | Mezcla avisos falsos y nunca bloquea | Bloquea en nuestras vistas; en las otras solo avisa |
| Script de la base | Sigue aunque una sentencia falle | Se detiene en el primer error y comprueba nuestras dos tablas |
| Pruebas | No había ninguna | Corre `LockerTest` y bloquea si falla |

No agregamos herramientas nuevas. Lo que ya era informativo se queda así. Snyk necesita una clave que no tenemos, y eso lo decimos en el video para que no parezca que pasó la revisión.

También se actualiza el `README.md` del proyecto: se menciona Casilleros y se corrigen las insignias del pipeline, que todavía apuntan a `USERNAME/REPO`.

## El video

Cinco minutos, más o menos así:

| Tiempo | Qué mostramos |
|---|---|
| 0:00 a 1:15 | Los dos nodos con sus IP y el diagrama de despliegue |
| 1:15 a 3:00 | El módulo funcionando, con el log del servidor a un lado. Al final apagamos el nodo 2 para que se vea el error 502 |
| 3:00 a 4:40 | El pipeline: la corrida de antes, la de ahora y qué encontró cada revisión de seguridad |
| 4:40 a 5:00 | Cierre y enlace del repositorio |

## Cómo sabemos que quedó

- El pipeline sale en verde con el módulo incluido.
- Si metemos un error a propósito en una rama de prueba, el pipeline lo detecta. Es la forma de comprobar que los arreglos sirven.
- El repositorio se puede clonar y levantar siguiendo el README.
