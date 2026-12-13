# Spec 3. Registrar, editar y eliminar casilleros

Aquí van los pasos 3 al 6 de la guía: controlador, vistas, router y menú. Es la parte más parecida a Miembros, así que partimos de ese código.

## Qué hay que hacer

1. `controllers/LockerController.php`, con comentarios que digan qué hace el CLIENTE y qué hace el SERVIDOR, igual que en el resto del proyecto.
2. `views/lockers/` con la lista, el formulario de alta y el de edición.
3. La línea `'locker' => 'LockerController'` en el arreglo `$controllers` de `public/index.php`.
4. El enlace "Casilleros" en el menú de `views/layouts/header.php`, y ahí mismo los mensajes nuevos de éxito y error.

La lista muestra número, ubicación, estado y quién lo tiene si está ocupado.

## Las rutas

Todas empiezan con `/index.php?controller=locker&action=`

| Acción | Método | Qué hace |
|---|---|---|
| `index` | GET | Muestra la lista |
| `create` | GET | Abre el formulario de alta |
| `store` | POST | Guarda el casillero nuevo |
| `edit` | GET | Abre el formulario de edición |
| `update` | POST | Guarda los cambios |
| `delete` | POST | Elimina |

En esto último nos separamos un poco de la guía, que elimina con un enlace GET. Con un enlace basta que el administrador abra una página tramposa para que se borre un casillero sin darse cuenta. Lo cambiamos por un botón que manda un POST, y cada formulario lleva un token que el servidor revisa antes de guardar. Esa revisión vive en `config/Csrf.php`. Si el token no cuadra respondemos 403, y si alguien entra por GET a una acción de guardar, 405.

## Validaciones

El formulario avisa en el navegador si falta algo, pero la validación que cuenta es la del servidor. Si hay un error, volvemos al formulario con el mensaje al lado del campo y sin perder lo que ya se había escrito.

Todo lo que se imprime pasa por `htmlspecialchars()`. Si la base falla, el detalle va al log y el usuario ve un mensaje normal.

## Cómo sabemos que quedó

- Se puede crear, editar y eliminar un casillero desde el navegador.
- Con un número repetido vuelve al formulario y explica por qué.
- Un casillero ocupado no deja que lo eliminen ni que lo pasen a mantenimiento.
- Escribir `<script>` en la ubicación se ve como texto y no se ejecuta.
