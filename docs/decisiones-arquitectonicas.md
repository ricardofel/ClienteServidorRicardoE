# Por qué lo hicimos así

Tres decisiones que conviene tener claras por si el docente pregunta. Lo que hay que construir está en [las specs](specs/).

## 1. El módulo se arma igual que Miembros

El proyecto ya tiene una forma de trabajar: todo entra por `public/index.php`, de ahí pasa a un controlador, el controlador usa un modelo y la vista devuelve HTML. La guía del estudiante explica esos mismos pasos para agregar cosas nuevas, así que Casilleros los sigue.

La otra opción era hacer una API y una interfaz aparte en JavaScript. El repositorio trae un intento de eso en `deploy-cliente.sh`, pero el archivo que genera tiene un error (declara dos veces `SERVER_URL`) y el navegador no lo carga. Arreglarlo y mantener dos formas de hacer lo mismo era demasiado para una noche.

Lo que perdemos es que cada acción recarga la página. Para este sistema no molesta.

## 2. Los dos nodos corren en Docker

La tarea pide que se vean dos nodos con su IP. Con Docker cada uno tiene la suya y todo cabe en un solo PC.

En el nodo cliente pusimos Nginx porque es lo que recomienda la guía. Recibe al navegador, entrega los estilos y le pide las páginas al servidor. Gracias a eso el log del servidor muestra la IP del cliente, que es justo lo que hay que enseñar en el video. También nos ahorra configurar CORS, porque para el navegador todo viene del mismo sitio.

La guía usa las IP `192.168.1.10` y `192.168.1.20` como ejemplo. Elegimos `172.28.0.10` y `172.28.0.20` para no chocar con la red de una casa, que suele ser `192.168.1.x`.

Otra diferencia: en el nodo 2 usamos Apache con PHP integrado en vez de PHP-FPM. Es lo mismo que hace XAMPP, que la guía propone para Windows, y hay menos que configurar.

PHP 8.1 es la versión que usa el pipeline. Ya no recibe parches de seguridad, así que después de la entrega convendría subirla en los dos lados.

## 3. Las asignaciones tienen su propia tabla

Lo más corto era poner una columna `member_id` en `lockers`. Funciona, pero al liberar el casillero se pierde quién lo tenía. Si después aparece dañado o con cosas olvidadas, no hay forma de saberlo.

Con una tabla aparte se guarda cada uso con sus fechas. A cambio hay una consulta un poco más larga para armar la lista.

Pensamos en guardar también un estado "ocupado" y lo descartamos: si ese estado y la asignación dijeran cosas distintas, no sabríamos a cuál creerle.
