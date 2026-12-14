# Por qué se hizo así

Las tres primeras decisiones son de Casilleros. Las otras cuatro llegaron con la ampliación, y una de ellas cambia parte de la primera.

La auditoría compara el sistema con los ADR CS-001 a CS-006 del curso. Aquí se cuenta cómo se aterrizaron en un gimnasio.

## 1. El módulo se arma igual que Miembros

El proyecto ya tiene una forma de trabajar: todo entra por `public/index.php`, de ahí pasa a un controlador, el controlador usa un modelo y la vista devuelve HTML. La guía del estudiante explica esos mismos pasos para agregar cosas nuevas, así que Casilleros los sigue.

La otra opción era hacer una API y una interfaz aparte en JavaScript. El repositorio trae un intento de eso en `deploy-cliente.sh`, pero el archivo que genera tiene un error (declara dos veces `SERVER_URL`) y el navegador no lo carga. Arreglarlo y mantener dos formas de hacer lo mismo era demasiado para una noche.

Lo que perdemos es que cada acción recarga la página. Para este sistema no molesta.

*Después de la ampliación:* la API sí se hizo (decisión 4), pero las pantallas siguieron saliendo del servidor. Los módulos nuevos repiten este mismo camino.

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

## 4. Un archivo manda sobre la API y los formularios

CS-002 pide una API con contrato, y CS-005 pide que el navegador y el servidor usen las mismas reglas. Las dos cosas se resolvieron con `config/openapi.json`.

Ahí dice, por ejemplo, que un servicio dura entre 5 y 480 minutos. La API rechaza un 500 porque lee ese archivo, y el formulario trae `max="480"` porque también lo lee. Cambiar el límite es cambiar un número en un lugar.

El contrato no alcanza para todo. Que queden unidades para vender depende de lo que haya en la base en ese instante, así que eso lo revisan los modelos.

Hay una deuda: por la API, Miembros, Clases y Pagos solo se pueden consultar. Los casilleros se asignan y se liberan, pero no se crean. Para lo demás están las pantallas.

## 5. Tokens propios en lugar de sesiones

La primera versión guardaba una sesión de PHP en el servidor. CS-004 lo prohíbe, porque si esa copia del servidor se apaga, sus usuarios se quedan fuera.

Ahora el navegador lleva un token firmado que vence a los 10 minutos y otro que sirve para pedir uno nuevo. El segundo se gasta al usarlo. Si aparece dos veces, alguien lo copió, y se cierra esa sesión entera.

El ADR sugiere dejar los tokens en manos de un servidor OAuth aparte. Sería un tercer componente que mantener para un sistema con una sola cuenta, así que los firma el mismo PHP. La clave sale del `.env` y, por ahora, cambiarla es un trabajo manual: los formularios que alguien tenga abiertos en ese momento dejan de servir y hay que recargarlos.

Al cerrar sesión queda un hueco conocido: un token ya entregado puede leer y guardar hasta que vence. Eliminar no, porque ahí sí se consulta la base.

## 6. Los avisos en vivo salen de la base

Cada tabla tiene un disparador que anota el cambio en `events`. El servidor revisa esa tabla dos veces por segundo y le avisa al navegador, que vuelve a pedir la lista que tenía abierta.

Anotarlo desde PHP era más corto, pero bastaba olvidar una línea en un módulo para que sus cambios pasaran en silencio. Con el disparador da igual si el cambio vino de una pantalla, de la API o de alguien escribiendo SQL.

El precio es una conexión abierta por pestaña y una tabla que solo crece. Para un gimnasio alcanza. Con cientos de pantallas a la vez habría que cambiarlo, y conviene limpiar `events` de vez en cuando.

## 7. Una tienda que se ve sin cuenta

CS-001 habla de una tienda que los buscadores puedan leer, y la administración del gimnasio está detrás de un inicio de sesión. La lista de productos era lo único que tenía sentido mostrar al público.

`/tienda` llega completa desde el servidor y funciona con el JavaScript apagado. El nodo cliente guarda cada página 10 segundos, de modo que un precio nuevo tarda como mucho eso en verse.

No tiene carrito ni cobros, porque el gimnasio vende en recepción.
